"""Ponto de entrada: python run.py"""
import logging
import os

from app import create_app

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

app = create_app()

if __name__ == "__main__":
    # Modo de depuração só quando pedido (FLASK_DEBUG=1): ele mostra detalhes técnicos dos erros.
    app.run(host="127.0.0.1", port=5000, debug=os.environ.get("FLASK_DEBUG") == "1")
