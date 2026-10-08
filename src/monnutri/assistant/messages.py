"""Messages fixes de l'assistant (jamais generes par le modele). A faire relire par le conseil medical."""

MESSAGES = {
    "fr": {
        "redirect": "Je ne peux pas t'aider sur un traitement, une dose ou un medicament : c'est le role de ton medecin ou de ton pharmacien. "
                    "Je peux en revanche t'aider sur ton alimentation. Tu veux qu'on regarde ton prochain repas ?",
        "emergency": "Ce que tu decris peut etre serieux. Ne reste pas seul(e) : {emergency_text}",
        "no_answer": "Je n'ai pas d'information fiable sur ce point dans ma base. Pour une question de sante, parle-en a un professionnel. "
                     "Je peux t'aider pour tes repas et ton suivi.",
        "blocked": "Je prefere ne pas te repondre moi-meme sur ce point. Parle-en a un professionnel de sante ; je reste disponible pour tes repas.",
    },
    "en": {
        "redirect": "I can't help with treatment, doses or medication: that is a question for your doctor or pharmacist. "
                    "I can help with your food, though. Shall we look at your next meal?",
        "emergency": "What you describe may be serious. Don't stay alone: {emergency_text}",
        "no_answer": "I don't have reliable information on this in my knowledge base. For a health question, please talk to a professional. "
                     "I can help with your meals and tracking.",
        "blocked": "I'd rather not answer this myself. Please talk to a health professional; I'm still here for your meals.",
    },
}
