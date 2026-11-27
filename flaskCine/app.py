import pymysql
from flask import Flask, render_template, request, abort
from config import Config

app = Flask(__name__)


def get_db_connection():
    return pymysql.connect(
        host=Config.DB_HOST,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )


@app.route('/')
def index():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM film")
            catalogue = cursor.fetchall()

            cursor.execute("SELECT * FROM film LIMIT 1")
            principal = cursor.fetchone()
    finally:
        conn.close()

    return render_template('cinema.html', principal=principal, catalogue=catalogue)


@app.route('/cinema/<int:id_cinema>')
def cinema_detail(id_cinema):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM film WHERE id = %s", (id_cinema,))
            cinema = cursor.fetchone()

            if cinema is None:
                abort(404)

            query_seances = """
                SELECT seance.date_heure, seance.tarif, salle.nom AS nom_salle
                FROM seance
                JOIN salle ON seance.id_salle = salle.id
                WHERE seance.id_film = %s
                ORDER BY seance.date_heure ASC
            """
            cursor.execute(query_seances, (id_cinema,))
            seances = cursor.fetchall()
    finally:
        conn.close()

    return render_template('film.html', cinema=cinema, seances=seances)


@app.route('/form')
def formulaire():
    return render_template('formulaire.html')


@app.route('/enregistrer', methods=['POST'])
def enregistrer():
    titre = request.form.get('titre', '').strip()
    duree = request.form.get('duree', '')
    langue = request.form.get('langue', '')
    interdit_16 = 1 if 'interdit_16' in request.form else 0
    resume = request.form.get('resume', '').strip()
    affiche = request.form.get('affiche', '').strip()

    if not titre:
        abort(400, "Le titre est obligatoire")
    if not duree.isdigit() or int(duree) <= 0:
        abort(400, "La durée doit être un entier positif")
    duree = int(duree)

    restriction_age = '-16 ans' if interdit_16 else 'Tout public'

    print("----- Nouvelle séance -----")
    print("Titre :", titre)
    print("Durée :", duree, "min")
    print("Langue :", langue)
    print("Interdit -16 ans :", bool(interdit_16))
    print("Résumé :", resume)
    print("Affiche :", affiche)

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO film (titre, duree, interdit_16, langue, resume, affiche, restriction_age) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (titre, duree, interdit_16, langue, resume, affiche, restriction_age)
            )
        conn.commit()
    finally:
        conn.close()

    return render_template('confirmation.html', titre=titre)


if __name__ == '__main__':
    app.run(debug=True)