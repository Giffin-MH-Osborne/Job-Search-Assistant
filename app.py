from flask import Flask, request, url_for, redirect, render_template, jsonify

app = Flask(__name__, template_folder="pages")

@app.route('/')
def home():
    return render_template('index.html')