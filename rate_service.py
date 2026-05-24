from flask import Flask, request, jsonify

app = Flask(__name__)

# Статические курсы: сколько рублей стоит 1 единица валюты
RATES = {
    'USD': 92.5,
    'EUR': 100.2
}

@app.route('/rate', methods=['GET'])
def get_rate():
    currency = request.args.get('currency')
    if not currency or currency not in RATES:
        return jsonify({"message": "UNKNOWN CURRENCY"}), 400
    try:
        return jsonify({"rate": RATES[currency]}), 200
    except Exception:
        return jsonify({"message": "UNEXPECTED ERROR"}), 500

if __name__ == '__main__':
    app.run(port=5001, debug=True)