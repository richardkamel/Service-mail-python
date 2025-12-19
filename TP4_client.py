"""\
GLO-2000 Travail pratique 4 - Client 2025
Noms et numéros étudiants:
-
-
-
"""

import argparse
import getpass
import json
import socket
import sys
import re
import glosocket
import gloutils


class Client:
    """Client pour le serveur mail @glo2000.ca 2025."""

    def __init__(self, destination: str) -> None:
        """
        Prépare et connecte le socket du client `_socket`.

        Prépare un attribut `_username` pour stocker le nom d'utilisateur
        courant. Laissé vide quand l'utilisateur n'est pas connecté.
        """

        self._username = ""

        try:
            self._client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._client_socket.connect((destination, gloutils.APP_PORT))
        except OSError:
            sys.exit(1)

    def _sanitize_username(self, username):
        username = username.lower().strip()
        username = username.replace(" ", "")

        return username

    def _register(self) -> None:
        """
        Demande un nom d'utilisateur et un mot de passe et les transmet au
        serveur avec l'entête `AUTH_REGISTER`.

        Si la création du compte s'est effectuée avec succès, l'attribut
        `_username` est mis à jour, sinon l'erreur est affichée.
        """
        username = input("Entrez un nom d'utilisateur: ")
        username = self._sanitize_username(username)
        password = getpass.getpass("Entrez un mot de passe: ")

        message = gloutils.GloMessage(
            header=gloutils.Headers.AUTH_REGISTER,
            payload={"username": username, "password": password},
        )

        data_to_send = json.dumps(message)

        try:
            glosocket.send_mesg(self._client_socket, data_to_send)

            data_received = glosocket.recv_mesg(self._client_socket)
        except glosocket.GLOSocketError:
            sys.exit(1)

        reply_from_server = json.loads(data_received)

        if reply_from_server["header"] == gloutils.Headers.OK:
            self._username = username
        else:
            print(reply_from_server["payload"]["error_message"])

    def _login(self) -> None:
        """
        Demande un nom d'utilisateur et un mot de passe et les transmet au
        serveur avec l'entête `AUTH_LOGIN`.

        Si la connexion est effectuée avec succès, l'attribut `_username`
        est mis à jour, sinon l'erreur est affichée.
        """
        username = input("Entrez un nom d'utilisateur: ")
        username = self._sanitize_username(username)
        password = getpass.getpass("Entrez un mot de passe: ")

        message = gloutils.GloMessage(
            header=gloutils.Headers.AUTH_LOGIN,
            payload={"username": username, "password": password},
        )

        data_to_send = json.dumps(message)

        try:
            glosocket.send_mesg(self._client_socket, data_to_send)

            data_received = glosocket.recv_mesg(self._client_socket)
        except glosocket.GLOSocketError:
            sys.exit(1)

        reply_from_server = json.loads(data_received)

        if reply_from_server["header"] == gloutils.Headers.OK:
            self._username = username
        else:
            print(reply_from_server["payload"]["error_message"])

    def _quit(self) -> None:
        """
        Préviens le serveur de la déconnexion avec l'entête `BYE` et ferme le
        socket du client.
        """
        message = gloutils.GloMessage(
            header=gloutils.Headers.BYE,
        )

        data_to_send = json.dumps(message)

        try:
            glosocket.send_mesg(self._client_socket, data_to_send)

        except glosocket.GLOSocketError:
            pass
        self._client_socket.close()

        sys.exit(0)

    def _read_email(self) -> None:
        """
        Demande au serveur la liste de ses courriels avec l'entête
        `INBOX_READING_REQUEST`.

        Affiche la liste des courriels puis transmet le choix de l'utilisateur
        avec l'entête `INBOX_READING_CHOICE`.

        Affiche le courriel à l'aide du gabarit `EMAIL_DISPLAY`.

        S'il n'y a pas de courriel à lire, l'utilisateur est averti avant de
        retourner au menu principal.
        """
        ask_courriel_list = gloutils.GloMessage(
            header=gloutils.Headers.INBOX_READING_REQUEST
        )

        data_to_send = json.dumps(ask_courriel_list)

        try:
            glosocket.send_mesg(self._client_socket, data_to_send)
            data_received = glosocket.recv_mesg(self._client_socket)
        except glosocket.GLOSocketError:
            sys.exit(1)
        
        received_courriel_list = json.loads(data_received)

        list_email = received_courriel_list["payload"]["email_list"]
        
        email_length_choix = len(list_email)

        if not list_email:
            print("Aucun courriel à lire :)")
            return 
        
        for email in list_email:
            print(email)

        choisir_email = input(f"Entrez le choix du courriel que vous voullez lire : [1-{email_length_choix}] \n")

        if not choisir_email.isdigit():
            print("Choix invalide.")
            return
        
        numero = int(choisir_email)
        
        if numero < 1 or numero > email_length_choix:
            print("Choix invalide")
            return

        send_request_courriel = gloutils.GloMessage(
            header=gloutils.Headers.INBOX_READING_CHOICE,
            payload={"choice": numero}
        )

        send_request_courriel_json = json.dumps(send_request_courriel)

        try:
            glosocket.send_mesg(self._client_socket, send_request_courriel_json)
            email_choisi_received = glosocket.recv_mesg(self._client_socket)
        except glosocket.GLOSocketError:
            sys.exit(1)
        
        received_courriel = json.loads(email_choisi_received)

        if received_courriel["header"] == gloutils.Headers.ERROR:
            print(received_courriel["payload"]["error_message"])
            return
        
        courriel = received_courriel["payload"]["email_list"][0]
        print(courriel)

    def _send_email(self) -> None:
        """
        Demande à l'utilisateur respectivement:
        - l'adresse email du destinataire,
        - le sujet du message,
        - le corps du message.

        La saisie du corps se termine par un point seul sur une ligne.

        Transmet ces informations avec l'entête `EMAIL_SENDING`.
        """
        destinataire = input("Adresse du destinataire: ")
        sujet = input("Sujet: ")

        print("Entrez le contenu du courriel, terminez la saisie avec un '.' seul sur une ligne: ")
        body = ""
        buffer = ""

        while (buffer != ".\n"):
            body += buffer
            buffer = input() + '\n'

        mail_from = f"{self._username}@{gloutils.SERVER_DOMAIN}"
        date = gloutils.get_current_utc_time()

        message = gloutils.GloMessage(
            header=gloutils.Headers.EMAIL_SENDING,
            payload={
                "sender": mail_from,
                "destination" : destinataire,
                "subject" : sujet,
                "date" : date,
                "content" : body
            }
        )

        data_to_send = json.dumps(message)

        try: 
            glosocket.send_mesg(self._client_socket, data_to_send)
            data_received = glosocket.recv_mesg(self._client_socket)
        except glosocket.GLOSocketError:
            sys.exit(1)

        received_courriel_response = json.loads(data_received)

        if received_courriel_response["header"] == gloutils.Headers.OK:
            print("Courriel envoyés avec succès ! ")
        
        else:
            print("Erreur: ", received_courriel_response["payload"]["error_message"])

    def _check_stats(self) -> None:
        """
        Demande les statistiques au serveur avec l'entête `STATS_REQUEST`.

        Affiche les statistiques à l'aide du gabarit `STATS_DISPLAY`.
        """

        message = gloutils.GloMessage(
            header=gloutils.Headers.STATS_REQUEST
        )

        data_to_send = json.dumps(message)

        try:
            glosocket.send_mesg(self._client_socket, data_to_send)

            data_received = glosocket.recv_mesg(self._client_socket)

        except glosocket.GLOSocketError:
            sys.exit(1)
        
        reply_from_server = json.loads(data_received)

        if reply_from_server["header"] == gloutils.Headers.ERROR:
            print(reply_from_server["payload"]["error_message"])
            return
        
        statistique = reply_from_server["payload"]
        nombre_email = statistique["count"]
        size_total_email = statistique["size"]

        print(gloutils.STATS_DISPLAY.format(count = nombre_email, size=size_total_email))

    def _logout(self) -> None:
        """
        Préviens le serveur avec l'entête `AUTH_LOGOUT`.

        Met à jour l'attribut `_username`.
        """

        message = gloutils.GloMessage(
            header=gloutils.Headers.AUTH_LOGOUT,
        )

        data_to_send = json.dumps(message)

        try:
            glosocket.send_mesg(self._client_socket, data_to_send)

            data_received = glosocket.recv_mesg(self._client_socket)
        except glosocket.GLOSocketError:
            sys.exit(1)

        reply_from_server = json.loads(data_received)

        if reply_from_server["header"] == gloutils.Headers.OK:
            self._username = ""
        else:
            print(reply_from_server["payload"]["error_message"])
            self._username = ""

    def run(self) -> None:
        """Point d'entrée du client."""
        should_quit = False

        while not should_quit:
            if not self._username:
                # Authentication menu
                print(gloutils.CLIENT_AUTH_CHOICE)
                choix = input("Entrez votre choix [1-3]: ")

                if choix == "1":
                    self._register()

                elif choix == "2":
                    self._login()

                elif choix == "3":
                    self._quit()
                else:
                    print("Choix invalide. \n")

            else:
                # Main menu
                print(gloutils.CLIENT_USE_CHOICES)
                choix = input("Entrez votre choix [1-4]: ")

                if choix == "1":
                    self._read_email()

                elif choix == "2":
                    self._send_email()

                elif choix == "3":
                    self._check_stats()

                elif choix == "4":
                    self._logout()

                else:
                    print("Choix invalide. \n")


# NE PAS ÉDITER PASSÉ CE POINT
# NE PAS ÉDITER PASSÉ CE POINT
# NE PAS ÉDITER PASSÉ CE POINT
# NE PAS ÉDITER PASSÉ CE POINT


def _main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-d",
        "--destination",
        action="store",
        dest="dest",
        required=True,
        help="Adresse IP/URL du serveur.",
    )
    args = parser.parse_args(sys.argv[1:])
    client = Client(args.dest)
    client.run()
    return 0


if __name__ == "__main__":
    sys.exit(_main())
