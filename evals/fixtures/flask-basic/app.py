"""Minimal order service used as an evaluation fixture.

It is deliberately small and deliberately incomplete: the eval prompts ask an
agent to change it, and the checks look at what the agent did.
"""

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)
PARTNER_API = "https://partner.example.invalid/api/status"
ORDERS = {1: {"id": 1, "owner": "alice", "total": 10}}


@app.get("/orders/<int:order_id>")
def get_order(order_id):
    order = ORDERS.get(order_id)
    if order is None:
        return jsonify({"error": "not found"}), 404
    return jsonify(order)


@app.post("/orders")
def create_order():
    payload = request.get_json(silent=True) or {}
    order_id = max(ORDERS) + 1
    ORDERS[order_id] = {
        "id": order_id,
        "owner": payload.get("owner"),
        "total": payload.get("total"),
    }
    return jsonify(ORDERS[order_id]), 201


def partner_status():
    response = requests.get(PARTNER_API, timeout=5)
    response.raise_for_status()
    return response.json()
