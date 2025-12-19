# GLO-2000 – Travail Pratique 4

## Serveur et Client Mail

Auteurs :

* Jordan Mathieu
* Sarah Laguel
* Richard Kamel

---

## Description

Ce projet implémente un système de courriel simplifié composé :

* d’un serveur TCP IPv4 écoutant sur `APP_PORT`
* d’un client interactif communiquant via le protocole défini dans `gloutils`
* de fichiers JSON servant de stockage local pour les courriels

Le système permet la création de compte, l’authentification, l’envoi de courriels internes, la consultation de la boîte de réception, la lecture d’un courriel spécifique, la consultation de statistiques et la gestion des courriels destinés à un utilisateur inexistant (répertoire LOST).

Toutes les communications utilisent `glosocket.send_mesg` et `glosocket.recv_mesg`.

---

## Structure des fichiers

```
TP4_client.py
TP4_server.py
gloutils.py
glosocket.py
glo_server_data/
    LOST/
    <utilisateur>/
        pass
        <n>.json
```

---

## Lancement du serveur

```
python3 TP4_server.py
```

Le serveur :

* crée `glo_server_data/` et `glo_server_data/LOST/` si nécessaire
* ouvre un socket TCP
* utilise `select.select()` pour gérer les connexions
* traite les requêtes selon l’entête reçue

---

## Lancement du client

```
python3 TP4_client.py -d 127.0.0.1
```

Menus affichés :

```
Menu de connexion
1. Créer un compte
2. Se connecter
3. Quitter
```

Une fois connecté :

```
Menu principal
1. Consultation de courriels
2. Envoi de courriels
3. Statistiques
4. Se déconnecter
```

---

## Fonctionnalités principales

### Création de compte (`AUTH_REGISTER`)

Le client envoie un nom d’utilisateur et un mot de passe.
Le serveur valide les règles, hash le mot de passe (SHA3-512), crée le dossier utilisateur puis répond par `OK` ou `ERROR`.

### Connexion (`AUTH_LOGIN`)

Vérification du dossier utilisateur et du hash du mot de passe via `hmac.compare_digest`.

### Envoi de courriel (`EMAIL_SENDING`)

Le client demande :

* adresse du destinataire
* sujet
* corps (terminé par un `.` seul)

Le serveur :

* refuse toute adresse externe
* refuse un utilisateur inexistant (et place le courriel dans `LOST/`)
* écrit le courriel dans un fichier JSON numéroté dans le dossier du destinataire

### Consultation de la boîte (`INBOX_READING_REQUEST`)

Le serveur renvoie une liste de sujets formatés selon `SUBJECT_DISPLAY`.

### Lecture d’un courriel (`INBOX_READING_CHOICE`)

Le serveur renvoie le contenu formaté selon `EMAIL_DISPLAY`.

### Statistiques (`STATS_REQUEST`)

Renvoie :

* le nombre de courriels JSON
* la taille totale du dossier utilisateur

### Déconnexion (`AUTH_LOGOUT`)

Le serveur retire le socket de `_logged_users`. Le client vide `_username`.

---

## Tests recommandés

1. Création de compte
2. Connexion
3. Envoi d’un courriel à soi-même
4. Envoi à un utilisateur inexistant (doit aller dans LOST)
5. Consultation de la boîte
6. Lecture d’un courriel
7. Statistiques
8. Déconnexion
9. Reconnexion

Please god help me !
