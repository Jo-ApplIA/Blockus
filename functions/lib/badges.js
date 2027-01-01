const DEFINITIONS = [
  { id: "first_account", name: "Premier compte", description: "Créer un compte Blockus.", icon: "🎫", category: "compte", rule: { type: "count", event: "account.created", count: 1 } },
  { id: "synora", name: "Bienvenue Synora", description: "Créer ou lier un compte Synora via le parcours officiel.", icon: "🌱", category: "compte", rule: { type: "count", event: "synora.linked", count: 1 } },
  { id: "display_name", name: "Identité choisie", description: "Définir son pseudo d’affichage.", icon: "🪪", category: "compte", rule: { type: "count", event: "profile.updated", feature: "display_name", count: 1 } },
  { id: "language", name: "Préférences linguistiques", description: "Choisir sa langue.", icon: "🌍", category: "compte", rule: { type: "count", event: "profile.updated", feature: "language", count: 1 } },
  { id: "first_message", name: "Premier contact", description: "Envoyer son premier message à Blockus.", icon: "💬", category: "conversation", rule: { type: "count", event: "chat.message", count: 1 } },
  { id: "first_explanation", name: "Curieux", description: "Demander une explication.", icon: "💡", category: "conversation", rule: { type: "count", event: "feature.used", feature: "explanation", count: 1 } },
  { id: "three_sections", name: "Explorateur", description: "Ouvrir au moins 3 sections de Blockus.", icon: "🧭", category: "conversation", rule: { type: "distinct", event: "section.viewed", field: "feature", count: 3 } },
  { id: "first_feedback", name: "Premier retour", description: "Laisser un feedback sur une réponse.", icon: "📣", category: "conversation", rule: { type: "count", event: "feedback.submitted", count: 1 } },
  { id: "privacy_preferences", name: "Maîtrise de ses données", description: "Modifier une préférence de confidentialité.", icon: "🔒", category: "compte", rule: { type: "count", event: "profile.updated", feature: "privacy", count: 1 } },
  { id: "tutorial", name: "Onboarding terminé", description: "Suivre le tutoriel de première utilisation.", icon: "🎓", category: "compte", rule: { type: "count", event: "tutorial.completed", count: 1 } },
  { id: "five_exchanges", name: "Premiers échanges", description: "Avoir 5 échanges répartis sur 3 jours.", icon: "🌱", category: "regularite", rule: { type: "count_and_days", event: "chat.message", count: 5, days: 3 } },
  { id: "ten_exchanges", name: "Habitué", description: "Avoir 10 échanges en 7 jours.", icon: "🔥", category: "regularite", rule: { type: "count", event: "chat.message", count: 10, windowDays: 7 } },
  { id: "seven_days", name: "Régulier", description: "Utiliser Blockus 7 jours différents dans le mois.", icon: "📅", category: "regularite", rule: { type: "distinct", event: "chat.message", field: "day", count: 7, windowDays: 30 } },
  { id: "three_sessions", name: "Variété", description: "Avoir 3 sessions de discussion distinctes.", icon: "🎛️", category: "regularite", rule: { type: "distinct", event: "chat.message", field: "session_id", count: 3 } },
  { id: "duo", name: "Duo", description: "Utiliser le mode Répondeur/Vérificateur.", icon: "🤖", category: "outils", rule: { type: "count", event: "feature.used", feature: "duo", count: 1 } },
  { id: "memory", name: "Mémorisette", description: "Enregistrer un souvenir avec consentement.", icon: "🧠", category: "outils", rule: { type: "count", event: "memory.saved", count: 1 } },
  { id: "style", name: "Style perso", description: "Activer l’adaptation de style.", icon: "🎨", category: "compte", rule: { type: "count", event: "profile.updated", feature: "style", count: 1 } },
  { id: "detailed_feedback", name: "Feedback détaillé", description: "Envoyer un retour avec commentaire.", icon: "📝", category: "conversation", rule: { type: "count", event: "feedback.detailed", count: 1 } },
  { id: "other_language", name: "Polyglotte", description: "Utiliser Blockus dans une autre langue que le français.", icon: "🗣️", category: "conversation", rule: { type: "count", event: "language.alternate", count: 1 } },
  { id: "reformulation", name: "Itératif", description: "Demander une reformulation.", icon: "↩️", category: "conversation", rule: { type: "count", event: "reformulation.requested", count: 1 } },
  { id: "code_explanation", name: "Code compréhensible", description: "Demander l’explication d’un code.", icon: "🧑‍💻", category: "outils", rule: { type: "count", event: "feature.used", feature: "code_explanation", count: 1 } },
  { id: "code_debug", name: "Débugger", description: "Demander la correction d’un bug.", icon: "🐛", category: "outils", rule: { type: "count", event: "feature.used", feature: "code_debug", count: 1 } },
  { id: "code_tests", name: "Testeur", description: "Demander la génération de tests.", icon: "✅", category: "outils", rule: { type: "count", event: "feature.used", feature: "code_tests", count: 1 } },
  { id: "web_search", name: "Recherche web", description: "Lancer une recherche web avec Blockus.", icon: "🔎", category: "outils", rule: { type: "count", event: "feature.used", feature: "web_search", count: 1 } },
  { id: "image", name: "Illustration", description: "Demander une image ou une illustration.", icon: "🎨", category: "outils", rule: { type: "count", event: "feature.used", feature: "image", count: 1 } },
  { id: "browser", name: "Navigateur", description: "Utiliser l’agent navigateur.", icon: "🕸️", category: "outils", rule: { type: "count", event: "feature.used", feature: "browser", count: 1 } },
  { id: "two_agents", name: "Équipe d’agents", description: "Utiliser 2 agents spécialisés.", icon: "🤝", category: "outils", rule: { type: "distinct", event: "agent.used", field: "feature", count: 2 } },
  { id: "translation", name: "Traducteur", description: "Demander une traduction.", icon: "🔁", category: "outils", rule: { type: "count", event: "feature.used", feature: "translation", count: 1 } },
  { id: "summary", name: "Resumeur", description: "Demander le résumé d’un texte.", icon: "📄", category: "outils", rule: { type: "count", event: "feature.used", feature: "summary", count: 1 } },
  { id: "text_analysis", name: "Analyste", description: "Demander l’analyse d’un texte.", icon: "🔍", category: "outils", rule: { type: "count", event: "feature.used", feature: "text_analysis", count: 1 } },
  { id: "revision_plan", name: "Planificateur", description: "Demander un plan de révision.", icon: "🗂️", category: "apprentissage", rule: { type: "count", event: "feature.used", feature: "revision_plan", count: 1 } },
  { id: "course_sheet", name: "Ficheur", description: "Demander une fiche de cours.", icon: "📚", category: "apprentissage", rule: { type: "count", event: "feature.used", feature: "course_sheet", count: 1 } },
  { id: "simple_explanation", name: "Pédagogue", description: "Demander une explication simple pour débutant.", icon: "🧒", category: "apprentissage", rule: { type: "count", event: "feature.used", feature: "simple_explanation", count: 1 } },
  { id: "math_steps", name: "Maths pas à pas", description: "Demander une résolution détaillée.", icon: "➗", category: "apprentissage", rule: { type: "count", event: "feature.used", feature: "math_steps", count: 1 } },
  { id: "quiz", name: "Quiz", description: "Lancer un quiz ou un exercice d’entraînement.", icon: "❓", category: "apprentissage", rule: { type: "count", event: "feature.used", feature: "quiz", count: 1 } },
  { id: "project_ideas", name: "Idées", description: "Demander des idées pour un projet.", icon: "💡", category: "creation", rule: { type: "count", event: "feature.used", feature: "project_ideas", count: 1 } },
  { id: "code_project", name: "Prototype", description: "Demander un petit programme ou script.", icon: "🛠️", category: "creation", rule: { type: "count", event: "feature.used", feature: "code_project", count: 1 } },
  { id: "documentation", name: "Documentation", description: "Demander de la documentation technique.", icon: "📖", category: "creation", rule: { type: "count", event: "feature.used", feature: "documentation", count: 1 } },
  { id: "code_optimization", name: "Optimisation", description: "Demander l’amélioration de du code.", icon: "⚡", category: "creation", rule: { type: "count", event: "feature.used", feature: "code_optimization", count: 1 } },
  { id: "safety", name: "Bon réflexe", description: "Terminer le parcours de bonnes pratiques de sécurité.", icon: "🛡️", category: "creation", rule: { type: "count", event: "feature.used", feature: "safety", count: 1 } },
  { id: "share", name: "Ambassadeur", description: "Partager le lien public de Blockus.", icon: "🔗", category: "communaute", rule: { type: "count", event: "share.completed", count: 1 } },
  { id: "newsletter", name: "Newsletter", description: "S’inscrire à la newsletter.", icon: "✉️", category: "communaute", rule: { type: "count", event: "newsletter.subscribed", count: 1 } },
  { id: "feature_suggestion", name: "Suggestion", description: "Proposer une fonctionnalité.", icon: "💬", category: "communaute", rule: { type: "count", event: "feature.suggested", count: 1 } },
  { id: "bug_report", name: "Signalement", description: "Signaler un bug avec des étapes de reproduction.", icon: "🐞", category: "communaute", rule: { type: "count", event: "bug.reported", count: 1 } },
  { id: "constructive_feedback", name: "Constructif", description: "Laisser 3 retours détaillés.", icon: "🤝", category: "communaute", rule: { type: "count", event: "feedback.detailed", count: 3 } },
  { id: "survey", name: "Satisfaction", description: "Répondre au questionnaire de satisfaction.", icon: "📋", category: "communaute", rule: { type: "count", event: "survey.completed", count: 1 } },
  { id: "ten_badges", name: "Collectionneur", description: "Obtenir 10 badges.", icon: "🏅", category: "paliers", rule: { type: "badges", count: 10 } },
  { id: "twenty_five_badges", name: "Collection complète", description: "Obtenir 25 badges.", icon: "🎖️", category: "paliers", rule: { type: "badges", count: 25 } },
  { id: "forty_badges", name: "Expert Blockus", description: "Obtenir 40 badges.", icon: "👑", category: "paliers", rule: { type: "badges", count: 40 } },
  { id: "all_badges", name: "Légende Blockus", description: "Obtenir tous les autres badges.", icon: "🌟", category: "paliers", rule: { type: "badges", count: 49 } }
];

export const BADGES = DEFINITIONS.map((badge, index) => ({ ...badge, position: index + 1 }));

function eventsForRule(events, rule, now) {
  let matching = events.filter((event) => event.event_type === rule.event && (!rule.feature || event.feature === rule.feature));
  if (rule.windowDays) {
    const cutoff = now.getTime() - rule.windowDays * 24 * 60 * 60 * 1000;
    matching = matching.filter((event) => Number.isFinite(Date.parse(event.occurred_at)) && Date.parse(event.occurred_at) >= cutoff);
  }
  return matching;
}

function matchesRule(rule, context) {
  if (rule.type === "badges") return context.earned.size >= rule.count;
  const events = eventsForRule(context.events, rule, context.now);
  if (rule.type === "count") return events.length >= rule.count;
  if (rule.type === "distinct") {
    return new Set(events.map((event) => event[rule.field]).filter(Boolean)).size >= rule.count;
  }
  if (rule.type === "count_and_days") {
    const days = new Set(events.map((event) => event.day || String(event.occurred_at).slice(0, 10)));
    return events.length >= rule.count && days.size >= rule.days;
  }
  return false;
}

export async function evaluateAndAwardBadges(env, userId, now = new Date()) {
  const user = await env.DB.prepare("SELECT id, created_at FROM users WHERE id = ?").bind(userId).first();
  if (!user) return [];
  const [eventsResult, badgesResult] = await Promise.all([
    env.DB.prepare("SELECT event_id, event_type, feature, session_id, day, occurred_at FROM usage_events WHERE user_id = ?").bind(userId).all(),
    env.DB.prepare("SELECT badge_id, earned_at FROM user_badges WHERE user_id = ?").bind(userId).all()
  ]);
  const events = [...(eventsResult.results || [])];
  if (!events.some((event) => event.event_id === `account:${user.id}`)) {
    events.push({
      event_id: `account:${user.id}`,
      event_type: "account.created",
      feature: null,
      session_id: null,
      day: String(user.created_at).slice(0, 10),
      occurred_at: user.created_at
    });
  }
  const earned = new Map((badgesResult.results || []).map((badge) => [badge.badge_id, badge.earned_at]));
  const awarded = [];
  for (const badge of BADGES) {
    if (earned.has(badge.id) || !matchesRule(badge.rule, { events, earned, now })) continue;
    const earnedAt = now.toISOString();
    await env.DB.prepare("INSERT OR IGNORE INTO user_badges (user_id, badge_id, earned_at) VALUES (?, ?, ?)")
      .bind(userId, badge.id, earnedAt).run();
    earned.set(badge.id, earnedAt);
    awarded.push(badge);
  }
  return awarded;
}

export function badgeSummary(badge) {
  const { rule, ...summary } = badge;
  return summary;
}

export async function listBadges(env, userId) {
  await evaluateAndAwardBadges(env, userId);
  const result = await env.DB.prepare("SELECT badge_id, earned_at FROM user_badges WHERE user_id = ?").bind(userId).all();
  const earned = new Map((result.results || []).map((badge) => [badge.badge_id, badge.earned_at]));
  return BADGES.map((badge) => ({ ...badgeSummary(badge), earnedAt: earned.get(badge.id) || null }));
}
