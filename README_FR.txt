BOT NARRATEUR TIKTOK — INSTALLATION

Ce projet est une vraie base d'application web. Il ne peut pas être hébergé automatiquement depuis cette conversation : il faut le lancer sur un serveur (ordinateur ou hébergeur) et y ajouter une clé API OpenAI.

FONCTIONS
- Import de vidéo depuis l'iPhone
- Analyse d'images extraites de la vidéo
- Narration en français simple
- Génération d'une voix off
- Sous-titres avec minutage
- Export MP4 avec voix, sous-titres et son original baissé

IMPORTANT
- Le bot traite un fichier vidéo importé, pas un lien TikTok. Télécharge d'abord la vidéo si tu as le droit de la réutiliser.
- L'analyse échantillonne jusqu'à 12 images. Ce n'est pas une compréhension parfaite de chaque image ou de chaque seconde.
- L'API OpenAI est payante selon l'utilisation. Ne partage jamais ta clé API.
- Le serveur doit avoir FFmpeg et FFprobe installés.

LANCEMENT (ordinateur ou serveur)
1. Installer Python 3.10+ et FFmpeg.
2. Décompresser le dossier.
3. Installer les dépendances :
   pip install -r requirements.txt
4. Définir la variable d'environnement OPENAI_API_KEY avec ta clé API.
5. Lancer :
   uvicorn app:app --host 0.0.0.0 --port 8000
6. Ouvrir http://ADRESSE_DU_SERVEUR:8000 dans Safari sur l'iPhone.

DÉPLOIEMENT
Pour l'utiliser partout depuis l'iPhone, déployer ce dossier sur un hébergeur qui accepte une application Python/FastAPI et FFmpeg. Ajouter OPENAI_API_KEY dans les variables secrètes de l'hébergeur. Utiliser HTTPS.

LIMITES À CONNAÎTRE
Le montage final conserve la vidéo source, baisse son audio d'origine et ajoute la voix off et les sous-titres. Le minutage des sous-titres vient de la transcription de la voix générée. Le montage ne découpe pas encore automatiquement les scènes. Le modèle et les voix disponibles peuvent évoluer.
