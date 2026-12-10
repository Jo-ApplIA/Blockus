# Encore plus d'anglais : matières, méthodes et vie de collégien.
# Contenu original Appl'IA.

NOTIONS = [
    {
        "id": "em.thales", "niveau": "3e", "lang": "en", "notion": "the intercept theorem (Thales)",
        "cours": "The intercept theorem (« théorème de Thalès » in French) works when two parallel lines cut two intersecting lines.\nIf (MN) is parallel to (BC), with M on [AB] and N on [AC], then:\nAM/AB = AN/AC = MN/BC.\nUse two equal ratios and cross-multiply to find a missing length.",
        "exo": "In triangle ABC, (MN) ∥ (BC), AM = 4 cm, AB = 10 cm and BC = 15 cm. Find MN.",
        "indices": ["Which ratio can you calculate with the given lengths?",
                    "AM/AB = 4/10. Set 4/10 = MN/15 and cross-multiply."],
        "tentative": "6 cm",
        "validation": "Correct! ✅ MN = 4 × 15 ÷ 10 = 6 cm. Makes sense: AM is 40% of AB, so MN is 40% of BC.",
        "erreur": "37.5 cm",
        "correction": "Check your cross-multiplication: you probably computed 15 × 10 ÷ 4. MN = 4 × 15 ÷ 10. Also, MN is inside the triangle, so it must be shorter than BC = 15 cm!",
    },
    {
        "id": "em.statistics", "niveau": "4e", "lang": "en", "notion": "mean, median and range",
        "cours": "To summarise data:\n• Mean: add all values, divide by how many there are.\n• Median: put values in order, take the middle one (or the average of the two middle ones if there's an even number).\n• Range: largest value − smallest value.\nExample: 3, 7, 8 → mean 6, median 7, range 5.",
        "exo": "Find the mean and median of: 12, 4, 9, 15, 10.",
        "indices": ["For the mean, add the 5 values and divide by 5.",
                    "For the median, first sort them: 4, 9, 10, 12, 15. Which one is in the middle?"],
        "tentative": "mean 10, median 10",
        "validation": "Spot on! ✅ Sum = 50, 50 ÷ 5 = 10. Sorted, the middle value is 10. Here mean and median happen to be equal.",
        "erreur": "mean 10, median 9",
        "correction": "The mean is right ✅. For the median, did you sort the values first? In order: 4, 9, 10, 12, 15. The middle value is the 3rd one.",
    },
    {
        "id": "em.renaissance", "niveau": "5e", "lang": "en", "notion": "the Renaissance and humanism",
        "cours": "The Renaissance (15th-16th centuries) began in Italy: artists rediscovered Ancient Greece and Rome, used perspective and painted realistic human bodies (Leonardo da Vinci, Michelangelo, Raphael).\nGutenberg's printing press (around 1450) spread books quickly and cheaply.\nHumanists (Erasmus, Rabelais, Montaigne) put human beings at the centre of thought and valued critical thinking and the study of ancient texts.",
        "exo": "Why was the printing press so important for humanism?",
        "indices": ["Before printing, how were books made? Were they cheap or rare?",
                    "Books were copied by hand, so they were rare. With printing, what happened to the spread of ideas?"],
        "tentative": "Because books became cheaper and faster to make, so humanist ideas spread across Europe.",
        "validation": "Exactly! ✅ Printing made books cheaper and more numerous, so humanist ideas and ancient texts reached many more readers.",
    },
    {
        "id": "em.colonisation", "niveau": "4e", "lang": "en", "notion": "European colonisation in the 19th century",
        "cours": "In the 19th century, European powers (mainly Britain and France) conquered huge territories in Africa and Asia.\nReasons: raw materials and markets for industry, power and prestige, and a so-called \"civilising mission\" based on a racist belief in European superiority.\nThe Berlin Conference (1884-85) divided Africa between European powers. Colonised peoples had fewer rights, suffered forced labour and exploitation, and resisted.",
        "exo": "Give two reasons why European countries colonised other territories in the 19th century.",
        "indices": ["Think about industry: what did European factories need?",
                    "There was also a justification Europeans gave themselves, the \"civilising mission\". What idea was it based on?"],
        "tentative": "To get raw materials for their factories, and because they wrongly believed they were superior and had to \"civilise\" others.",
        "validation": "Very good! ✅ An economic reason and an ideological one (a racist idea of superiority). You could add a political reason: rivalry between powers for prestige.",
    },
    {
        "id": "em.plate_tectonics", "niveau": "4e", "lang": "en", "notion": "plate tectonics",
        "cours": "The Earth's surface is broken into large plates that move a few centimetres a year.\n• Divergent boundaries: plates move apart (mid-Atlantic ridge), magma rises and creates new crust.\n• Convergent boundaries: plates collide; one may sink under the other (subduction), or mountains form (Himalayas, Alps).\nMost earthquakes and volcanoes occur at plate boundaries.",
        "exo": "Why does Japan have so many earthquakes?",
        "indices": ["Where do most earthquakes happen: in the middle of plates or at their boundaries?",
                    "Japan sits where several plates meet, and one plate sinks under another. What's that called?"],
        "tentative": "Because Japan is at the boundary of several plates, in a subduction zone.",
        "validation": "Exactly! ✅ Several plates meet there, with subduction zones: friction causes earthquakes, and the sinking plate melts and feeds volcanoes.",
    },
    {
        "id": "em.ph", "niveau": "3e", "lang": "en", "notion": "acids, bases and pH",
        "cours": "pH measures how acidic a solution is, from 0 to 14:\n• pH < 7: acidic (lemon juice, vinegar)\n• pH = 7: neutral (pure water)\n• pH > 7: basic/alkaline (soapy water, bleach)\nDiluting an acid with water raises its pH towards 7. Always wear goggles with strong acids or bases!",
        "exo": "Vinegar has a pH of 3. If you add lots of water, what happens to the pH?",
        "indices": ["Is vinegar acidic, neutral or basic?",
                    "Water is neutral (pH 7). Mixing moves the pH towards… which value?"],
        "tentative": "It goes up towards 7 but stays acidic.",
        "validation": "Correct! ✅ Dilution raises the pH towards 7; the solution becomes less acidic but stays below 7.",
    },
    {
        "id": "em.crush", "niveau": "cycle4", "lang": "en", "notion": "crushes and feelings",
        "dialogues": [
            ["How do I know if my crush likes me back?",
             "Ah, the big question! 😄 There's no magic sign, but some clues: they come to talk to you often, remember what you told them, laugh at your jokes (even the bad ones), reply quickly.\n\nThe only real way to know is to get to know each other better: chat in a group, share something you both like. If one day you go for it, do it privately and simply, not in front of the whole class.\n\nAnd if it's not mutual, that's not a failure: it happens to everyone and says nothing about your worth. 💙 (Also… is your homework done? 😏)"],
        ],
    },
    {
        "id": "em.friends", "niveau": "cycle4", "lang": "en", "notion": "friendship problems",
        "dialogues": [
            ["My best friend is ignoring me and I don't know why",
             "That kind of silence is really hard, especially with a best friend. 😕 Often it's a misunderstanding, or something they're going through that has nothing to do with you.\n\nTry this:\n1. Talk to them one-on-one (not in front of others): « Are you okay? I feel like you're upset with me, did I do something? »\n2. Listen to the end without defending yourself straight away.\n3. If you made a mistake, apologise sincerely; if not, explain your side calmly.\n\nIf they're not ready to talk, give them a little time. Want to prepare what you could say?"],
            ["Someone keeps provoking me, I'm going to fight him after school",
             "I get that you're fed up, being provoked every day is exhausting. 😤 But fighting is the fastest way to get YOURSELF in trouble, even if he started it: exclusion, disciplinary hearing, maybe even a police complaint if he's hurt. And you could get hurt too.\n\nWhat works better: don't react to his provocations (that's what he wants), stay with your friends, and tell a teacher or the CPE. If he targets you every day, it may be bullying, and it's the adults' job to deal with it. If you feel unsafe after school, tell an adult BEFORE. What exactly is he doing?"],
        ],
    },
    {
        "id": "em.rights", "niveau": "cycle4", "lang": "en", "notion": "teen rights online",
        "dialogues": [
            ["Someone posted a video of me without asking, can I get it removed?",
             "Yes, absolutely! 👍 That's your right to your own image: nobody can post a video of you without your consent.\n\n1. Ask the person calmly to delete it.\n2. If they refuse, report it on the platform (privacy violation).\n3. If people start mocking you, tell the CPE; in France you can also call 3018, they can get content removed quickly.\n\nYou don't have to put up with it."],
        ],
    },
    {
        "id": "em.careers_it", "niveau": "3e", "lang": "en", "notion": "careers in computing",
        "dialogues": [
            ["I want to be an ethical hacker, where do I start?",
             "Great goal! 🔐 Ethical hackers are cybersecurity experts who look for weaknesses to PROTECT systems, always with the owner's permission. It's a real, in-demand job.\n\nHow to start legally:\n1. Learn the basics: Python, how the internet and networks work, Linux.\n2. Practise on platforms built for it, where hacking is ALLOWED: CTF challenges (« Capture The Flag ») like Root-Me (French). There's also a national competition for French pupils, « Passe ton hack d'abord ».\n3. Golden rule: never test anything without written permission (a friend's account, the school website, the neighbour's Wi-Fi…). That would be illegal, even as a joke.\n\nCan you already code a bit? I can give you a first Python mini-challenge."],
        ],
    },
    {
        "id": "em.homework_first", "niveau": "cycle4", "lang": "en", "notion": "getting back to homework",
        "dialogues": [
            ["I can't be bothered to do my homework",
             "Totally normal to feel that sometimes! 😅 Trick: don't think about the whole thing, just the first 10 minutes. Set a timer, phone in another room, and start with the easiest exercise. Starting is the hardest part; after that it usually rolls.\n\nWhat do you have to do? Tell me and we'll split it into small steps together. 💪"],
        ],
    },
]
