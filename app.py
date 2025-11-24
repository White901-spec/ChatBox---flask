from flask import Flask, request, jsonify, render_template
from datetime import datetime
from decimal import Decimal, InvalidOperation, getcontext
import re

getcontext().prec = 28  # Decimal

app = Flask(__name__)

def safe_arithmetic(msg: str):
    s = msg.lower().strip()

    # padrões com símbolos (ex: 3 + 4, 5.2 * 3)
    symbol_re = re.compile(r'(-?\d+(?:[\.,]\d+)?)\s*([\+\-\*/x×])\s*(-?\d+(?:[\.,]\d+)?)')
    m = symbol_re.search(s)
    if m:
        a_txt, op, b_txt = m.group(1), m.group(2), m.group(3)
        a = Decimal(a_txt.replace(',', '.'))
        b = Decimal(b_txt.replace(',', '.'))
        return compute_decimal(a, op, b)

    # padrões com palavras em PT
    word_re = re.compile(r'(-?\d+(?:[\.,]\d+)?)\s*(mais|somar|menos|subtrair|vezes|multiplicar|x|multiplicado|dividir|dividido|por)\s*\s*(-?\d+(?:[\.,]\d+)?)')
    m2 = word_re.search(s)
    if m2:
        a_txt, word_op, b_txt = m2.group(1), m2.group(2), m2.group(3)
        a = Decimal(a_txt.replace(',', '.'))
        b = Decimal(b_txt.replace(',', '.'))
       
        if word_op in ('mais', 'somar'):
            op = '+'
        elif word_op in ('menos','subtrair'):
            op = '-'
        elif word_op in ('vezes','multiplicar','x','multiplicado'):
            op = '*'
        elif word_op in ('dividir','dividido','por'):
            op = '/'
        else:
            return None
        return compute_decimal(a, op, b)

    # também suportar formatos tipo "somar 2 e 3"
    alt_re = re.compile(r'(somar|adicionar|subtrair|multiplicar|dividir)\s+(-?\d+(?:[\.,]\d+)?)\s*(?:e|,|\s)\s*(-?\d+(?:[\.,]\d+)?)')
    m3 = alt_re.search(s)
    if m3:
        verb, a_txt, b_txt = m3.group(1), m3.group(2), m3.group(3)
        a = Decimal(a_txt.replace(',', '.'))
        b = Decimal(b_txt.replace(',', '.'))
        if verb in ('somar','adicionar'):
            op = '+'
        elif verb == 'subtrair':
            op = '-'
        elif verb == 'multiplicar':
            op = '*'
        else:
            op = '/'
        return compute_decimal(a, op, b)

    return None

def compute_decimal(a: Decimal, op: str, b: Decimal):
    try:
        if op == '+' :
            res = a + b
        elif op == '-':
            res = a - b
        elif op in ('*', 'x', '×'):
            res = a * b
        elif op == '/':
            if b == 0:
                return "Erro: divisão por zero."
            res = a / b
        else:
            return None
    except (InvalidOperation, Exception):
        return "Erro no cálculo."
    # remover zeros desnecessários e mostrar como string
    return format_decimal(res)

def format_decimal(d: Decimal):
    # transforma em string legível: 4.0 -> 4 ; 2.5 -> 2.5
    tup = d.normalize().as_tuple()
    if d == d.to_integral():
        return str(d.quantize(Decimal(1)))
    else:
        # remover trailing zeros
        s = format(d.normalize(), 'f')
        return s

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
def process():
    data = request.json or {}
    msg = (data.get('message') or '').strip()
    if not msg:
        return jsonify({'reply': "Envie uma pergunta ou operação."})

    s = msg.lower()

    # hora
    if 'hora' in s or 'que horas' in s:
        now = datetime.now()
        return jsonify({'reply': now.strftime("Hora: %H:%M")})

    # data
    if 'data' in s or 'dia' in s or 'hoje' in s:
        today = datetime.now()
        return jsonify({'reply': today.strftime("Data: %d/%m/%Y")})

    # tentar detectar conta
    calc = safe_arithmetic(msg)
    if calc is not None:
        return jsonify({'reply': f"Resultado: {calc}"})

    # respostas simples pré-definidas
    if any(w in s for w in ('oi','olá','ola','bom dia','boa tarde','boa noite')):
        return jsonify({'reply': "Olá! Pergunte a hora, a data ou envie uma conta (ex: 2+2 ou 3 vezes 4)."})

    # fallback
    return jsonify({'reply': "Desculpe — não entendi. Peça a hora, data ou faça uma conta (ex: 12 / 4 ou 7 menos 2)."})

if __name__ == '__main__':
    app.run(debug=True)
