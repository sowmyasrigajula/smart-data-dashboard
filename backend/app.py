from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
import os

app = Flask(__name__)
CORS(app)

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), '..', 'frontend')

# Serve frontend pages
@app.route('/')
def index():
    return send_from_directory(FRONTEND_DIR, 'login.html')

@app.route('/<path:filename>')
def serve_frontend(filename):
    return send_from_directory(FRONTEND_DIR, filename)

# Register API blueprints
from routes.auth_routes import auth_bp
from routes.stocks_routes import stocks_bp
from routes.mf_routes import mf_bp
from routes.currency_routes import currency_bp
from routes.fuel_routes import fuel_bp
from routes.budget_routes import budget_bp
from routes.posts_routes import posts_bp
from routes.comments_routes import comments_bp
from routes.dashboard_routes import dashboard_bp
from routes.analytics_routes import analytics_bp
from routes.news_routes import news_bp
from routes.crypto_routes import crypto_bp
from routes.weather_routes import weather_bp
from routes.trends_routes import trends_bp
from routes.profile_routes import profile_bp

from routes.sports_routes import sports_bp
from routes.movies_routes import movies_bp

app.register_blueprint(auth_bp)
app.register_blueprint(stocks_bp)
app.register_blueprint(mf_bp)
app.register_blueprint(currency_bp)
app.register_blueprint(fuel_bp)
app.register_blueprint(budget_bp)
app.register_blueprint(posts_bp)
app.register_blueprint(comments_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(analytics_bp)
app.register_blueprint(news_bp)
app.register_blueprint(crypto_bp)
app.register_blueprint(weather_bp)
app.register_blueprint(trends_bp)
app.register_blueprint(profile_bp)

app.register_blueprint(sports_bp)
app.register_blueprint(movies_bp)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
