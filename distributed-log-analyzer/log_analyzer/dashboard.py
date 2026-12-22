def create_app(master):
 from flask import Flask,jsonify
 app=Flask(__name__)
 @app.get('/api/status')
 def status(): return jsonify(master.status())
 @app.get('/api/report')
 def report(): return jsonify(master.final_report().to_dict())
 @app.get('/')
 def home(): return '<h1>Distributed Log Analyzer</h1><p>See <a href="/api/status">status</a>.</p>'
 return app
