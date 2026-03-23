from flask import Flask, render_template, request, jsonify
from datetime import datetime
import json
import os

app = Flask(__name__)

DATA_FILE = 'data.json'

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        'vaults': [
            {'id': 1, 'name': 'الخزينة الرئيسية', 'balance': 0.0, 'currency': 'USD', 'color': '#00d4ff'},
            {'id': 2, 'name': 'خزينة PayPal', 'balance': 0.0, 'currency': 'USD', 'color': '#00b4d8'},
            {'id': 3, 'name': 'خزينة Crypto', 'balance': 0.0, 'currency': 'USD', 'color': '#7b2d8b'},
        ],
        'transactions': [],
        'next_vault_id': 4,
        'next_tx_id': 1
    }

def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/data', methods=['GET'])
def get_data():
    data = load_data()
    transactions = data['transactions']
    
    total_revenue = sum(t['sell_price'] for t in transactions)
    total_cost = sum(t['buy_price'] for t in transactions)
    total_profit = total_revenue - total_cost
    
    stats = {
        'total_transactions': len(transactions),
        'total_revenue': total_revenue,
        'total_cost': total_cost,
        'total_profit': total_profit,
        'profit_margin': (total_profit / total_revenue * 100) if total_revenue > 0 else 0
    }
    
    return jsonify({
        'vaults': data['vaults'],
        'transactions': sorted(transactions, key=lambda x: x['date'], reverse=True),
        'stats': stats
    })

@app.route('/api/transaction', methods=['POST'])
def add_transaction():
    data = load_data()
    body = request.get_json()
    
    product_name = body.get('product_name', '').strip()
    buy_price = float(body.get('buy_price', 0))
    sell_price = float(body.get('sell_price', 0))
    vault_buy_id = int(body.get('vault_buy_id', 0))
    vault_sell_id = int(body.get('vault_sell_id', 0))
    notes = body.get('notes', '').strip()
    
    if not product_name or buy_price <= 0 or sell_price <= 0:
        return jsonify({'error': 'بيانات غير صحيحة'}), 400
    
    profit = sell_price - buy_price
    
    # Update vault balances
    for vault in data['vaults']:
        if vault['id'] == vault_buy_id:
            vault['balance'] -= buy_price
        if vault['id'] == vault_sell_id:
            vault['balance'] += sell_price
    
    tx = {
        'id': data['next_tx_id'],
        'product_name': product_name,
        'buy_price': buy_price,
        'sell_price': sell_price,
        'profit': profit,
        'profit_pct': (profit / buy_price * 100) if buy_price > 0 else 0,
        'vault_buy_id': vault_buy_id,
        'vault_sell_id': vault_sell_id,
        'notes': notes,
        'date': datetime.now().isoformat()
    }
    
    data['transactions'].append(tx)
    data['next_tx_id'] += 1
    save_data(data)
    
    return jsonify({'success': True, 'transaction': tx})

@app.route('/api/transaction/<int:tx_id>', methods=['DELETE'])
def delete_transaction(tx_id):
    data = load_data()
    tx = next((t for t in data['transactions'] if t['id'] == tx_id), None)
    if not tx:
        return jsonify({'error': 'العملية غير موجودة'}), 404
    
    # Reverse vault changes
    for vault in data['vaults']:
        if vault['id'] == tx['vault_buy_id']:
            vault['balance'] += tx['buy_price']
        if vault['id'] == tx['vault_sell_id']:
            vault['balance'] -= tx['sell_price']
    
    data['transactions'] = [t for t in data['transactions'] if t['id'] != tx_id]
    save_data(data)
    return jsonify({'success': True})

@app.route('/api/vault', methods=['POST'])
def add_vault():
    data = load_data()
    body = request.get_json()
    name = body.get('name', '').strip()
    color = body.get('color', '#00d4ff')
    currency = body.get('currency', 'USD')
    initial = float(body.get('initial_balance', 0))
    
    if not name:
        return jsonify({'error': 'اسم الخزينة مطلوب'}), 400
    
    vault = {
        'id': data['next_vault_id'],
        'name': name,
        'balance': initial,
        'currency': currency,
        'color': color
    }
    data['vaults'].append(vault)
    data['next_vault_id'] += 1
    save_data(data)
    return jsonify({'success': True, 'vault': vault})

@app.route('/api/vault/<int:vault_id>', methods=['DELETE'])
def delete_vault(vault_id):
    data = load_data()
    data['vaults'] = [v for v in data['vaults'] if v['id'] != vault_id]
    save_data(data)
    return jsonify({'success': True})

@app.route('/api/vault/<int:vault_id>/adjust', methods=['POST'])
def adjust_vault(vault_id):
    data = load_data()
    body = request.get_json()
    amount = float(body.get('amount', 0))
    
    for vault in data['vaults']:
        if vault['id'] == vault_id:
            vault['balance'] += amount
            break
    
    save_data(data)
    return jsonify({'success': True})

if __name__ == '__main__':
    app.run(debug=False, port=80)
