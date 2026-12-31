from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import verification


def test_verification_targets_facts_math_and_code():
    assert verification.should_verify("Quelle est la date de sortie ?")
    assert verification.should_verify("Calcule 17 × 6")
    assert verification.should_verify("Corrige ce script Python")
    assert not verification.should_verify("Salut")
    assert verification.should_verify("Peux-tu relire cette phrase ?")


def test_web_policy_targets_fresh_or_uncertain_facts():
    assert verification.should_search_web("Quelle est la population actuelle de la France ?")
    assert verification.should_search_web("Donne-moi le prix récent du bitcoin")
    assert not verification.should_search_web("Calcule 2 + 2")
    assert not verification.should_search_web("Corrige ce script Python avec la date et la source")
    assert not verification.should_search_web("Écris une chanson qui est touchante")


def test_verdict_parsing_distinguishes_validation_and_correction():
    assert not verification.correction_needed("VERDICT: VALIDÉE")
    assert not verification.correction_needed("VERDICT: VALIDÉE — aucune erreur")
    assert verification.correction_needed("VERDICT: CORRECTION — la date est fausse")
    assert not verification.correction_needed("")


def test_refine_response_stops_when_verifier_validates():
    calls = []

    def verify(draft):
        calls.append(draft)
        return "VERDICT: VALIDÉE"

    def revise(draft, feedback):
        raise AssertionError("la révision ne doit pas être appelée")

    assert verification.refine_response("brouillon", verify, revise) == "brouillon"
    assert calls == ["brouillon"]


def test_refine_response_revises_then_rechecks():
    verdicts = iter(["VERDICT: CORRECTION — ajoute une source", "VERDICT: VALIDÉE"])
    revisions = []

    def verify(draft):
        return next(verdicts)

    def revise(draft, feedback):
        revisions.append((draft, feedback))
        return "réponse corrigée"

    result = verification.refine_response("brouillon", verify, revise, max_turns=2)
    assert result == "réponse corrigée"
    assert len(revisions) == 1


def test_refine_response_is_bounded():
    verdicts = iter(["VERDICT: CORRECTION"] * 5)

    def verify(_draft):
        return next(verdicts)

    def revise(draft, _feedback):
        return draft + " !"

    result = verification.refine_response("départ", verify, revise, max_turns=2)
    assert result == "départ !"


def test_prompts_name_the_two_roles_and_forbid_invented_tools():
    verifier = verification.verifier_prompt(["- web(test) → résultat"])
    revision = verification.revision_prompt("VERDICT: CORRECTION", ["résultat"])
    assert "seconde instance" in verifier
    assert "<outil:web:requête>" in verifier
    assert "aucun autre outil" in verifier
    assert "Blockus Répondant" in revision
    assert "sans balises d'outil" in revision
