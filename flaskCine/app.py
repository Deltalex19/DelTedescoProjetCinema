import pymysql
from flask import Flask, render_template, request, abort, jsonify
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


# Requête des prochaines séances d'une salle (par NUMÉRO de salle, pas par id)
QUERY_SEANCES_SALLE = """
    SELECT seance.date_heure, film.titre, film.langue, film.interdit_16
    FROM seance
    JOIN salle ON seance.id_salle = salle.numero
    JOIN film  ON seance.id_film  = film.id
    WHERE salle.numero = %s
      AND seance.date_heure >= NOW()
    ORDER BY seance.date_heure ASC
"""


def version_film(langue):
    """VF -> 'F', toute autre langue (VOSTR) -> 'O'."""
    return "F" if langue == "francais" else "O"


# ---------------------------------------------------------------
# Gestion globale des erreurs de base de données (pages HTML)
# ---------------------------------------------------------------
@app.errorhandler(pymysql.MySQLError)
def erreur_bdd(e):
    print("Erreur BDD :", e)
    return "<h1>Erreur</h1><p>La base de données est momentanément indisponible.</p>", 500


# ---------------------------------------------------------------
# Pages du site
# ---------------------------------------------------------------
@app.route('/')
def index():
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM film")
            catalogue = cursor.fetchall()

    # Film à l'affiche : le premier de la liste
    principal = catalogue[0] if catalogue else None

    return render_template('cinema.html', principal=principal, catalogue=catalogue)


@app.route('/cinema/<int:id_cinema>')
def cinema_detail(id_cinema):
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM film WHERE id = %s", (id_cinema,))
            cinema = cursor.fetchone()

            if cinema is None:
                abort(404)

            cursor.execute(
                """
                SELECT seance.date_heure, seance.tarif, salle.nom AS nom_salle
                FROM seance
                JOIN salle ON seance.id_salle = salle.numero
                WHERE seance.id_film = %s
                ORDER BY seance.date_heure ASC
                """,
                (id_cinema,)
            )
            seances = cursor.fetchall()

    return render_template('film.html', cinema=cinema, seances=seances)


@app.route('/seances/<int:num_salle>')
def seances(num_salle):
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(QUERY_SEANCES_SALLE, (num_salle,))
            lignes = cursor.fetchall()

    print("Salle", num_salle, ":", lignes)

    return render_template('seances.html', num_salle=num_salle, seances=lignes)


# ---------------------------------------------------------------
# Route appelée par la carte Arduino : réponse JSON
# ---------------------------------------------------------------
@app.route('/getseance/<int:num_salle>')
def get_seance(num_salle):
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(QUERY_SEANCES_SALLE, (num_salle,))
                lignes = cursor.fetchall()
    except pymysql.MySQLError as e:
        print("Erreur BDD :", e)
        return jsonify({"erreur": "Base de données indisponible"}), 500

    resultat = [
        {
            "horaire": l['date_heure'].strftime('%Hh%M'),
            "titre": l['titre'],
            "version": version_film(l['langue']),
            "interdiction": "16" if l['interdit_16'] else ""
        }
        for l in lignes
    ]

    return jsonify(resultat)


# ---------------------------------------------------------------
# Formulaire d'ajout d'un film
# ---------------------------------------------------------------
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

    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO film (titre, duree, interdit_16, langue, resume, affiche, restriction_age) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (titre, duree, interdit_16, langue, resume, affiche, restriction_age)
            )
        conn.commit()

    return render_template('confirmation.html', titre=titre)


if __name__ == '__main__':
    app.run(debug=True)