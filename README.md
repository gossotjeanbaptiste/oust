<img src="static/logo.svg" alt="" width="96">

# Oust

Outil local : génère des lettres d'effacement RGPD pour des data brokers, les envoie après relecture et suit les réponses.

```powershell
python -m pip install -r requirements.txt
python app.py
```

Puis ouvrir http://127.0.0.1:5000

## Envoi direct par e-mail (facultatif)

Avec Gmail, créer un mot de passe d'application (https://myaccount.google.com/apppasswords), puis dans le terminal, avant `python app.py` :

```powershell
$env:SMTP_USER = Read-Host "Adresse Gmail"
$env:SMTP_PASSWORD = Read-Host "Mot de passe d'application"
```

Ces valeurs disparaissent à la fermeture du terminal. Autre fournisseur : définir aussi `SMTP_HOST` et `SMTP_PORT` (SSL, 465 par défaut).

## Données

Tout est dans `data.db`, non chiffré. Le fichier survit à la fermeture de l'app ; le copier suffit pour le sauvegarder.
Pour ajouter un broker, compléter `brokers.json` (`lang` : `fr` ou `en`).

Contacts : https://github.com/datenanfragen/data (CC0), instantané de décembre 2026.

Tests : `python -m unittest`
