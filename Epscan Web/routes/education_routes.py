from flask import Blueprint, render_template


education = Blueprint("education", __name__)


@education.get("/edukasi")
def education_page():
    return render_template("edukasi.html")
