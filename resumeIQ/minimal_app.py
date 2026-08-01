from flask import Flask
from flask_sqlalchemy import SQLAlchemy
app = Flask(__name__)
db = SQLAlchemy()
@app.route('/')
def hello():
    return 'Hello, World!'
if __name__ == '__main__':
    print('Starting minimal app...')
    app.run(port=5001)
