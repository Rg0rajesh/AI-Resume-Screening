import sys
sys.stdout.reconfigure(line_buffering=True)
print("Starting granular test...")
print("1. Importing os")
import os
print("2. Importing json")
import json
print("3. Importing csv")
import csv
print("4. Importing io")
import io
print("5. Importing pdfplumber")
import pdfplumber
print("6. Importing flask")
from flask import Flask
print("7. Importing flask_sqlalchemy")
from flask_sqlalchemy import SQLAlchemy
print("8. Importing flask_login")
from flask_login import LoginManager
print("9. Importing models (db)")
from models import db
print("10. Importing clean_text from nlp_utils")
from nlp_utils import clean_text
print("11. Importing calculate_ats_score from ats_scorer")
from ats_scorer import calculate_ats_score
print("12. Importing parse_chatbot_query from chatbot")
from chatbot import parse_chatbot_query
print("13. Importing send_shortlist_email from email_utils")
from email_utils import send_shortlist_email
print("Test completed successfully.")
