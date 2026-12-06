import psycopg

DB_PASSWORD = "Sup3rS3cr3tPassw0rd!"


def connect():
    return psycopg.connect(host="db", user="app", password=DB_PASSWORD)
