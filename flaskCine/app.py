import os
from flask import Flask, render_template, abort
from flask_mysqldb import MySQL
from dotenv import load_dotenv

# Chargement des variables d'environnement
load_dotenv(dotenv_path='config.env')

app = Flask(__name__)

# Configuration de Flask-MySQLdb
app.config['MYSQL_HOST'] = os.getenv('MYSQL_HOST', 'mysql-deltalex.alwaysdata.net')
app.config['MYSQL_USER'] = os.getenv('MYSQL_USER', 'deltalex')
app.config['MYSQL_PASSWORD'] = os.getenv('MYSQL_PASSWORD', 'Patate12.31240')
app.config['MYSQL_DB'] = os.getenv('MYSQL_DB', 'deltalex_cinema')  # <-- Mets le nom exact de ta BDD ici
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

mysql = MySQL(app)


@app.route('/')
def index():
    cursor = mysql.connection.cursor()

    # Récupération de tous les films pour alimenter la grille du site
    cursor.execute("SELECT * FROM film")
    catalogue = cursor.fetchall()

    # Sélection du film Vedette (on prend arbitrairement le premier de la liste)
    cursor.execute("SELECT * FROM film LIMIT 1")
    principal = cursor.fetchone()

    cursor.close()
    return render_template('cinema.html', principal=principal, catalogue=catalogue)


@app.route('/cinema/<int:id_cinema>')
def cinema_detail(id_cinema):
    cursor = mysql.connection.cursor()

    # 1. On va chercher les détails du film sélectionné
    cursor.execute("SELECT * FROM film WHERE id = %s", (id_cinema,))
    cinema = cursor.fetchone()

    if cinema is None:
        cursor.close()
        abort(404)

    # 2. On récupère les séances de ce film avec le nom de la salle (jointure SQL)
    query_seances = """
                    SELECT seance.date_heure, seance.tarif, salle.nom as nom_salle
                    FROM seance
                             JOIN salle ON seance.id_salle = salle.id
                    WHERE seance.id_film = %s
                    ORDER BY seance.date_heure ASC \
                    """
    cursor.execute(query_seances, (id_cinema,))
    seances = cursor.fetchall()

    cursor.close()
    return render_template('film.html', cinema=cinema, seances=seances)


if __name__ == '__main__':
    # debug=True te permettra de voir les erreurs s'il y a un souci de connexion
    app.run(debug=True)
