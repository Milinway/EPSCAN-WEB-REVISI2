from __future__ import annotations

from flask import Blueprint, current_app, jsonify, redirect, render_template, url_for


main = Blueprint("main", __name__)


@main.get("/")
def index():
    return render_template("index.html")


@main.get("/panduan")
def guide():
    return render_template("panduan.html")


@main.get("/arsitektur")
def architecture():
    return redirect(url_for("main.guide", _anchor="arsitektur"))


@main.get("/sop")
def sop():
    return redirect(url_for("main.guide", _anchor="langkah"))


@main.get("/api/status")
def api_status():
    info = current_app.extensions["prediction_service"].model_info
    return jsonify(
        {
            "application": "EPSCAN",
            "status": "ok",
            "modalities": {
                modality: {
                    "mode": value.mode,
                    "backend": value.backend_name,
                    "ready": value.ready,
                    "message": value.message,
                }
                for modality, value in info.items()
            },
        }
    )
