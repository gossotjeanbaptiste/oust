"""Génère une lettre RGPD en tirant une variante par section ; le socle légal reste présent dans toutes."""
import random

TEXTS = {
    "fr": {
        "subject": ["Demande d'effacement de mes données personnelles (RGPD)",
                    "Exercice de mes droits RGPD : accès, opposition et effacement",
                    "RGPD, article 17 : suppression de mes données"],
        "opening": ["Madame, Monsieur,\n\nJe vous écris pour exercer mes droits sur les données personnelles que vous détenez à mon sujet.",
                    "Bonjour,\n\nJ'ai des raisons de penser que votre société traite des données personnelles me concernant, et je souhaite exercer mes droits.",
                    "À l'attention du délégué à la protection des données,\n\nPar ce message, j'exerce les droits que me confère le Règlement (UE) 2016/679 (RGPD)."],
        "identity": "Voici les informations permettant de retrouver mes données :\n{identity}",
        "request": ["Je vous demande :\n- de m'indiquer quelles données vous détenez sur moi, leur source et leurs destinataires (article 15) ;\n- de cesser de les utiliser à des fins de prospection, profilage compris (article 21) ;\n- de les effacer ensuite intégralement (article 17) ;\n- d'informer de cet effacement chaque destinataire à qui elles ont été transmises (article 19).",
                    "En application de l'article 15, merci de me communiquer les données que vous détenez sur moi, leur origine et leurs destinataires. Je m'oppose par ailleurs à tout traitement à des fins de prospection, profilage compris (article 21), et je demande l'effacement de l'ensemble de ces données (article 17). Vous voudrez bien notifier cet effacement aux destinataires concernés (article 19).",
                    "Ma demande porte sur quatre points :\n1. L'accès à mes données, à leur source et à la liste de leurs destinataires (article 15).\n2. L'arrêt de toute utilisation à des fins de prospection ou de profilage associé (article 21).\n3. L'effacement complet de mes données (article 17).\n4. La notification de cet effacement aux destinataires (article 19)."],
        "consent": ["Si un traitement repose sur mon consentement, je le retire par la présente.",
                    "Je retire également tout consentement que j'aurais pu donner à ces traitements."],
        "deadline": ["Vous disposez d'un délai d'un mois pour me répondre (article 12, paragraphe 3).",
                     "Conformément à l'article 12, paragraphe 3, j'attends votre réponse dans un délai d'un mois."],
        "limits": ["Merci de n'utiliser les informations de ce message que pour traiter ma demande. Si vous ne détenez aucune donnée sur moi, merci de me le confirmer.",
                   "Les informations ci-dessus ne doivent servir qu'au traitement de cette demande. Si aucune donnée ne me concerne, une simple confirmation me suffit."],
        "closing": ["Cordialement,", "Bien cordialement,", "Je vous prie d'agréer mes salutations distinguées."],
        "followup_subject": "Relance : {subject}",
        "followup": ["Je n'ai pas reçu de réponse satisfaisante à ma demande du {date}, alors que le délai d'un mois prévu à l'article 12, paragraphe 3 du RGPD est écoulé. Sans réponse de votre part, je saisirai la CNIL (article 77). Je renouvelle ma demande ci-dessous.",
                     "Ma demande du {date} est restée sans suite satisfaisante malgré l'expiration du délai d'un mois (article 12, paragraphe 3 du RGPD). Je la renouvelle ci-dessous et me réserve le droit de déposer une réclamation auprès de la CNIL (article 77)."],
        "labels": ("Nom", "E-mail", "Adresse"),
    },
    "en": {
        "subject": ["Request for erasure of my personal data (GDPR)",
                    "Exercise of my GDPR rights: access, objection and erasure",
                    "GDPR Article 17: deletion of my data"],
        "opening": ["Dear Sir or Madam,\n\nI am writing to exercise my rights over the personal data you hold about me.",
                    "Hello,\n\nI have reason to believe that your company processes personal data about me, and I wish to exercise my rights.",
                    "To the Data Protection Officer,\n\nWith this message I exercise my rights under Regulation (EU) 2016/679 (GDPR). I live in France."],
        "identity": "These details should allow you to locate my data:\n{identity}",
        "request": ["I request that you:\n- tell me what data you hold about me, its source and its recipients (Article 15);\n- stop using it for direct marketing, including related profiling (Article 21);\n- then erase all of it (Article 17);\n- notify every recipient it was disclosed to of this erasure (Article 19).",
                    "Under Article 15, please provide the data you hold about me, its origin and its recipients. I also object to any processing for direct marketing, including related profiling (Article 21), and I request the erasure of all this data (Article 17). Please notify the recipients concerned of this erasure (Article 19).",
                    "My request covers four points:\n1. Access to my data, its source and the list of its recipients (Article 15).\n2. An end to any use for direct marketing or related profiling (Article 21).\n3. Complete erasure of my data (Article 17).\n4. Notification of this erasure to the recipients (Article 19)."],
        "consent": ["Where any processing is based on my consent, I hereby withdraw it.",
                    "I also withdraw any consent I may have given to this processing."],
        "deadline": ["You have one month to respond (Article 12(3)).",
                     "In accordance with Article 12(3), I expect your reply within one month."],
        "limits": ["Please use the details in this message only to handle my request. If you hold no data about me, please confirm this.",
                   "The details above may only be used to process this request. If you hold no data about me, a simple confirmation is enough."],
        "closing": ["Kind regards,", "Best regards,", "Yours faithfully,"],
        "followup_subject": "Reminder: {subject}",
        "followup": ["I have not received a satisfactory reply to my request of {date}, although the one month period set by Article 12(3) GDPR has passed. Without a reply, I will lodge a complaint with the CNIL, the French supervisory authority (Article 77). I repeat my request below.",
                     "My request of {date} has not been properly answered, although the one month deadline has expired (Article 12(3) GDPR). I repeat it below and reserve the right to lodge a complaint with the CNIL, the French supervisory authority (Article 77)."],
        "labels": ("Name", "Email", "Address"),
    },
}


def generate(profile, lang, first_sent=None):
    """Renvoie (objet, corps). first_sent (date de la première demande) produit une relance."""
    t = TEXTS[lang]
    pick = lambda key: random.choice(t[key])
    values = (profile["name"], profile["email"], profile["address"])
    identity = "\n".join(f"- {label} : {value}" if lang == "fr" else f"- {label}: {value}"
                         for label, value in zip(t["labels"], values) if value)
    subject, opening = pick("subject"), pick("opening")
    parts = [opening]
    if first_sent:
        subject = t["followup_subject"].format(subject=subject)
        date = first_sent.strftime("%d/%m/%Y") if lang == "fr" else first_sent.isoformat()
        parts.append(pick("followup").format(date=date))
    parts += [t["identity"].format(identity=identity), pick("request"), pick("consent"),
              pick("deadline"), pick("limits"), pick("closing") + "\n" + profile["name"]]
    return subject, "\n\n".join(parts)
