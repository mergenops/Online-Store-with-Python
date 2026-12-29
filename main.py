"""Entry point. Start the API with: python main.py"""

from dotenv import load_dotenv

from online_store import create_app
from online_store.settings import load_settings

load_dotenv()
app = create_app(load_settings())

if __name__ == "__main__":
    app.run()
