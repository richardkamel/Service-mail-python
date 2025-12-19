"""\
GLO-2000 Travail pratique 4 - Serveur 2025
Noms et numéros étudiants:
- Jordan Mathieu
- Sarah Laguel
- Richard Kamel
"""

import hashlib
import hmac
import json
import os
import select
import socket
import sys

import glosocket
import gloutils
import re


class Server:
    """Serveur mail @glo2000.ca 2025."""

    def __init__(self) -> None:
        """
        Prépare le socket du serveur `_server_socket`
        et le met en mode écoute.

        Prépare les attributs suivants:
        - `_client_socs` une liste des sockets clients.
        - `_logged_users` un dictionnaire associant chaque
            socket client à un nom d'utilisateur.

        S'assure que les dossiers de données du serveur existent.
        """
        # self._server_socket
        # self._client_socs
        # self._logged_users
        # ...

        # prepapre le serveur
        try:
            self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self._server_socket.bind(("", gloutils.APP_PORT))
            self._server_socket.listen()

        except OSError:
            sys.exit(1)

        # prepare la liste de client connecter
        self._client_socs = []

        # Un dictionnaire pour les clients logged in
        self._logged_users = {}

        # creation des dossiers
        data_dir = gloutils.SERVER_DATA_DIR
        lost_dir = os.path.join(data_dir, gloutils.SERVER_LOST_DIR)

        if not os.path.exists(data_dir):
            os.makedirs(data_dir)

        if not os.path.exists(lost_dir):
            os.makedirs(lost_dir)

    def cleanup(self) -> None:
        """Ferme toutes les connexions résiduelles."""
        for client_soc in self._client_socs:
            client_soc.close()
        self._server_socket.close()

    def _accept_client(self) -> None:
        """Accepte un nouveau client."""
        client_soc, _ = self._server_socket.accept()
        self._client_socs.append(client_soc)

    def _remove_client(self, client_soc: socket.socket) -> None:
        """Retire le client des structures de données et ferme sa connexion."""

        if client_soc in self._logged_users:
            del self._logged_users[client_soc]

        if client_soc in self._client_socs:
            self._client_socs.remove(client_soc)

        client_soc.close()

    def _create_account(
        self, client_soc: socket.socket, payload: gloutils.AuthPayload
    ) -> gloutils.GloMessage:
        """
        Crée un compte à partir des données du payload.

        Si les identifiants sont valides, créee le dossier de l'utilisateur,
        associe le socket au nouvel l'utilisateur et retourne un succès,
        sinon retourne un message d'erreur.
        """
        username = payload["username"]
        password = payload["password"]

        errors = []

        # === Test sur le Username ===
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", username):
            errors.append("Le nom d'utilisateur est invalide.")

        # === Test sur le password ===
        if len(password) < 10:
            errors.append("Le mot de passe doit au moins 10 caracètres.")

        if not any(i.isdigit() for i in password):
            errors.append("Le mot de passe doit contenir au moins un chiffre.")

        if not any(i.islower() for i in password):
            errors.append(
                "Le mot de passe doit contenir au moins une lettre minuscule."
            )

        if not any(i.isupper() for i in password):
            errors.append(
                "Le mot de passe doit contenir au moins une lettre majuscule."
            )

        if errors:
            return gloutils.GloMessage(
                header=gloutils.Headers.ERROR,
                payload={"error_message": "\n".join(errors)},
            )

        # Check if usernmame is alreadu taken
        chemin = gloutils.SERVER_DATA_DIR
        user_list = os.listdir(chemin)

        for existing_user in user_list:
            if existing_user.lower() == username.lower():
                return gloutils.GloMessage(
                    header=gloutils.Headers.ERROR,
                    payload={"error_message": "Le nom d'utilisateur est déjà pris."},
                )

        # create the dirr
        user_dir = os.path.join(chemin, username)
        os.makedirs(user_dir, exist_ok=True)

        # hassh the password
        password_hash = hashlib.sha3_512()
        password_hash.update(password.encode("utf-8"))
        password_hashed = password_hash.hexdigest()

        # make the password file and store it !
        password_file = os.path.join(user_dir, gloutils.PASSWORD_FILENAME)

        with open(password_file, "w", encoding="utf-8") as f:
            f.write(password_hashed)

        self._logged_users[client_soc] = username

        return gloutils.GloMessage(header=gloutils.Headers.OK)

    def _login(
        self, client_soc: socket.socket, payload: gloutils.AuthPayload
    ) -> gloutils.GloMessage:
        """
        Vérifie que les données fournies correspondent à un compte existant.

        Si les identifiants sont valides, associe le socket à l'utilisateur et
        retourne un succès, sinon retourne un message d'erreur.
        """

        username = payload["username"]
        password = payload["password"]

        chemin = gloutils.SERVER_DATA_DIR
        user_dir = os.path.join(chemin, username)

        if not os.path.isdir(user_dir):
            return gloutils.GloMessage(
                header=gloutils.Headers.ERROR,
                payload={"error_message": "L'utilisateur n'existe pas"},
            )

        password_file = os.path.join(user_dir, gloutils.PASSWORD_FILENAME)

        try:
            with open(password_file, "r", encoding="utf-8") as f:
                password_stocker = f.read().strip()
        except OSError:
            return gloutils.GloMessage(
                header=gloutils.Headers.ERROR,
                payload={
                    "error_message": "Nom d'utilisateur ou mot de passe invalide. "
                },
            )

        password_hash = hashlib.sha3_512()
        password_hash.update(password.encode("utf-8"))
        password_hash_verification = password_hash.hexdigest()

        if not hmac.compare_digest(password_stocker, password_hash_verification):
            return gloutils.GloMessage(
                header=gloutils.Headers.ERROR,
                payload={
                    "error_message": "Nom d'utilisateur ou mot de passe invalide."
                },
            )

        self._logged_users[client_soc] = username

        return gloutils.GloMessage(header=gloutils.Headers.OK)

    def _logout(self, client_soc: socket.socket) -> None:
        """Déconnecte un utilisateur."""
        if client_soc in self._logged_users:
            del self._logged_users[client_soc]

    def _get_email_list(self, client_soc: socket.socket) -> gloutils.GloMessage:
        """
        Récupère la liste des courriels de l'utilisateur associé au socket.
        Les éléments de la liste sont construits à l'aide du gabarit
        SUBJECT_DISPLAY et sont ordonnés du plus récent au plus ancien.

        Une absence de courriel n'est pas une erreur, mais une liste vide.
        """
        if client_soc not in self._logged_users:
            return gloutils.GloMessage(
                header=gloutils.Headers.ERROR,
                payload={"error_message": "Utilisateur non authentifié."},
            )

        username = self._logged_users[client_soc]
        client_directory = os.path.join(gloutils.SERVER_DATA_DIR, username)

        email_json = []
        for file in os.listdir(client_directory):
            if file == gloutils.PASSWORD_FILENAME:
                continue
            if file.endswith(".json"):
                email_json.append(file)

        email_json.sort(key=lambda f: int(f.split(".")[0]), reverse=True)

        email_list = []

        number = 1
        for filename in email_json:
            filepath = os.path.join(client_directory, filename)
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    mail = json.load(f)
            except (OSError, json.JSONDecodeError):
                continue

            sender = mail.get("sender", "")
            subject = mail.get("subject", "")
            date = mail.get("date", "")

            formatter_courriel = gloutils.SUBJECT_DISPLAY.format(
                number=number,
                sender=sender,
                subject=subject,
                date=date,
            )

            email_list.append(formatter_courriel)
            number += 1

        return gloutils.GloMessage(
            header=gloutils.Headers.OK, payload={"email_list": email_list}
        )

    def _get_email(
        self, client_soc: socket.socket, payload: gloutils.EmailChoicePayload
    ) -> gloutils.GloMessage:
        """
        Récupère le contenu de l'email dans le dossier de l'utilisateur associé
        au socket.
        """
        if client_soc not in self._logged_users:
            return gloutils.GloMessage(
                header=gloutils.Headers.ERROR,
                payload={"error_message": "Utilisateur non authentifié."},
            )

        username = self._logged_users[client_soc]
        client_directory = os.path.join(gloutils.SERVER_DATA_DIR, username)

        # Récupérer les fichiers JSON
        email_json = []
        for file in os.listdir(client_directory):
            if file == gloutils.PASSWORD_FILENAME:
                continue
            if file.endswith(".json"):
                email_json.append(file)

        # Trier du plus récent au plus ancien
        email_json.sort(key=lambda f: int(f.split(".")[0]), reverse=True)

        choix_du_courriel = payload["choice"]

        # Vérifier si le numéro est valide
        if choix_du_courriel < 1 or choix_du_courriel > len(email_json):
            return gloutils.GloMessage(
                header=gloutils.Headers.ERROR,
                payload={"error_message": "Courriel invalide."},
            )

        # Trouver le fichier correspondant
        filename = email_json[choix_du_courriel - 1]
        filepath = os.path.join(client_directory, filename)

        # Lire le JSON du courriel
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                mail = json.load(f)
        except (OSError, json.JSONDecodeError):
            return gloutils.GloMessage(
                header=gloutils.Headers.ERROR,
                payload={"error_message": "Courriel invalide."},
            )

        sender = mail.get("sender", "")
        destination = mail.get("destination", "")
        subject = mail.get("subject", "")
        date = mail.get("date", "")
        body = mail.get("content", "")

        # Construire l'affichage complet
        full_text = gloutils.EMAIL_DISPLAY.format(
            sender=sender, to=destination, subject=subject, date=date, body=body
        )

        # Retourner le message complet
        return gloutils.GloMessage(
            header=gloutils.Headers.OK,
            payload={"email_list": [full_text]},
        )

    def _get_stats(self, client_soc: socket.socket) -> gloutils.GloMessage:
        """
        Récupère le nombre de courriels et la taille du dossier et des fichiers
        de l'utilisateur associé au socket.
        """
        if client_soc not in self._logged_users:
            return gloutils.GloMessage(
                header=gloutils.Headers.ERROR,
                payload={"error_message": "Utilisateur non authentifié."},
            )

        username = self._logged_users[client_soc]
        client_directory = os.path.join(gloutils.SERVER_DATA_DIR, username)

        # Combien il y a de file json qui sont email
        email_json = []
        for file in os.listdir(client_directory):
            if file == gloutils.PASSWORD_FILENAME:
                continue
            if file.endswith(".json"):
                email_json.append(file)

        nombre_email = len(email_json)

        # Voir le size de chaque file
        size_total_email = 0
        for file in os.listdir(client_directory):
            file_retourner = os.path.join(client_directory, file)
            size_total_email += os.path.getsize(file_retourner)

        return gloutils.GloMessage(
            header=gloutils.Headers.OK,
            payload={"count": nombre_email, "size": size_total_email},
        )

    def _send_email(self, payload: gloutils.EmailContentPayload) -> gloutils.GloMessage:
        """
        Détermine si l'envoi est interne ou externe et:
        - Si l'envoi est interne, écris le message tel quel dans le dossier
        du destinataire.
        - Si le destinataire n'existe pas, place le message dans le dossier
        SERVER_LOST_DIR et considère l'envoi comme un échec.
        - Si le destinataire est externe, considère l'envoi comme un échec.

        Retourne un messange indiquant le succès ou l'échec de l'opération.
        """

        # Serveur verifie si le destinaire est externe
        email_destination = payload["destination"]

        if not email_destination.endswith("@" + gloutils.SERVER_DOMAIN):
            # veut dire que le email est externe
            return gloutils.GloMessage(
                header=gloutils.Headers.ERROR,
                payload={"error_message": "Adresse externe ou invalide"}
            )
        
        # Verifie si le destinataire est interne
        username = email_destination.split("@")[0]
        client_directory = os.path.join(gloutils.SERVER_DATA_DIR, username)

        if not os.path.isdir(client_directory):
            lost_directory = os.path.join(
                gloutils.SERVER_DATA_DIR, gloutils.SERVER_LOST_DIR
            )

            lost_files = []
            for filename in os.listdir(lost_directory):
                if filename.endswith(".json"):
                    lost_files.append(filename)

            numero_fichier_existant = []
            for filename in lost_files:
                numero_trouver = filename.split(".")[0]
                try:
                    numero = int(numero_trouver)
                    numero_fichier_existant.append(numero)
                except ValueError:
                    pass

            if numero_fichier_existant:
                max_num = max(numero_fichier_existant)
            else:
                max_num = 0

            prochain_numero = max_num + 1

            nouveau_fichier = os.path.join(lost_directory, f"{prochain_numero}.json")
            # Ecrire dans le folder lost
            try: 
                with open(nouveau_fichier, "w", encoding="utf-8") as file:
                    json.dump(payload, file)
            except OSError:
                pass

            return gloutils.GloMessage(
                header=gloutils.Headers.ERROR,
                payload={"error_message": "Le destinataire n'existe pas"}
            )
        
        # Enregister le courriel
        client_file = []
        for filename in os.listdir(client_directory):
            if filename.endswith(".json"):
                client_file.append(filename)

        numero_fichier_existant = []
        for filename in client_file:
            numero_trouver = filename.split(".")[0]
            try:
                numero = int(numero_trouver)
                numero_fichier_existant.append(numero)
            except ValueError:
                pass

        
        if numero_fichier_existant:
            max_num = max(numero_fichier_existant)
        else:
            max_num = 0

        prochain_numero = max_num + 1
        nouveau_fichier = os.path.join(client_directory, f"{prochain_numero}.json")
        # Ecrire dans le folder du client
        try: 
            with open(nouveau_fichier, "w", encoding="utf-8") as file:
                json.dump(payload, file)
        except OSError:
            return gloutils.GloMessage(
                header=gloutils.Headers.ERROR,
                payload={"error_message": "Impossible d'enregistrer le courriel."}
            )

        return gloutils.GloMessage(header=gloutils.Headers.OK)

    def run(self):
        """Point d'entrée du serveur."""
        while True:
            # Attendre activité sur socket serveur + clients
            readable, _, _ = select.select(
                [self._server_socket] + self._client_socs, [], []
            )
            # Gestion des client
            for soc in readable:

                # Connexion d’un nouveau client
                if soc is self._server_socket:
                    self._accept_client()
                    continue

                # Lecture d’un message d’un client existant
                try:
                    data = glosocket.recv_mesg(soc)
                except glosocket.GLOSocketError:
                    self._remove_client(soc)
                    continue

                # Décodage JSON
                try:
                    message = json.loads(data)
                except json.JSONDecodeError:
                    self._remove_client(soc)
                    continue

                # Get la reponse du client et l'envoyer vers la bonne methode avec le header et le payload
                header = message.get("header")
                payload = message.get("payload")

                # === MENU 1 ===
                # Quand on veux se connecter ou login

                # 1. Creer un compte
                if header == gloutils.Headers.AUTH_REGISTER:
                    data = self._create_account(soc, payload)

                # 2. Se connecter
                elif header == gloutils.Headers.AUTH_LOGIN:
                    data = self._login(soc, payload)

                # 3. Quitter
                elif header == gloutils.Headers.BYE:
                    self._remove_client(soc)
                    continue

                # === MENU 2 ===
                # Quand on est connecter

                # 1. Consulter les courriels
                elif header == gloutils.Headers.INBOX_READING_REQUEST:
                    data = self._get_email_list(soc)

                # 2. Consulter un email precis qui vient de la liste de courriel !
                elif header == gloutils.Headers.INBOX_READING_CHOICE:
                    data = self._get_email(soc, payload)

                # Envoyer un courriel
                elif header == gloutils.Headers.EMAIL_SENDING:
                    data = self._send_email(payload)

                # Statistiques
                elif header == gloutils.Headers.STATS_REQUEST:
                    data = self._get_stats(soc)

                # Se deconnecter
                elif header == gloutils.Headers.AUTH_LOGOUT:
                    self._logout(soc)
                    data = gloutils.GloMessage(header=gloutils.Headers.OK)

                else:
                    data = gloutils.GloMessage(
                        header=gloutils.Headers.ERROR,
                        payload={"error_message": "Requête inconnue."},
                    )

                # 5) Retour de réponse
                try:
                    glosocket.send_mesg(soc, json.dumps(data))
                except glosocket.GLOSocketError:
                    self._remove_client(soc)


# NE PAS ÉDITER PASSÉ CE POINT
# NE PAS ÉDITER PASSÉ CE POINT
# NE PAS ÉDITER PASSÉ CE POINT
# NE PAS ÉDITER PASSÉ CE POINT


def _main() -> int:
    server = Server()
    try:
        server.run()
    except KeyboardInterrupt:
        server.cleanup()
    return 0


if __name__ == "__main__":
    sys.exit(_main())
