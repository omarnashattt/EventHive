"""Consistent JSON response envelope used by every endpoint.

Success: {"success": true,  "message": str, "data": any}
Error:   {"success": false, "message": str, "errors": {field: msg} | null}
"""
from flask import jsonify


def success(data=None, message="OK", status=200):
    return jsonify({"success": True, "message": message, "data": data}), status


def error(message, status=400, errors=None):
    return jsonify({"success": False, "message": message, "errors": errors}), status
