from flask import Flask, request, jsonify
import os
from dotenv import load_dotenv
from typing import Dict, Any
from dynaconf import Dynaconf
from backend.saas_fulfillment_apis.azure_saas_manager import AzureSaaSManager

config_file = "/home/azureuser/config/on_premise_config.toml"
secret_config_file = "/home/azureuser/config/.secrets.toml"



# Create Flask app
app = Flask(__name__)
cfg = Dynaconf(settings_files=[config_file,secret_config_file])

# Initialize the AzureSaaSManager with environment variables
def get_saas_manager():
    return AzureSaaSManager(cfg=cfg, app=app)

# Error handler for API exceptions
@app.errorhandler(Exception)
def handle_exception(e):
    app.logger.error(f"Unexpected error: {str(e)}")
    return jsonify({
        "error": "An unexpected error occurred",
        "message": str(e)
    }), 500

# Token Resolution API
@app.route('/api/resolve-token', methods=['POST'])
def resolve_token():
    try:
        data = request.json
        if not data or 'token' not in data:
            return jsonify({"error": "Missing token parameter"}), 400
        
        saas_manager = get_saas_manager()
        result = saas_manager.resolve_token(data['token'])
        
        if "error" in result:
            return jsonify(result), 400
        
        return jsonify(result)
    except Exception as e:
        app.logger.error(f"Error in resolve_token: {str(e)}")
        return jsonify({"error": str(e)}), 500

# Get All Subscriptions API
@app.route('/api/subscriptions', methods=['GET'])
def get_all_subscriptions():
    try:
        saas_manager = get_saas_manager()
        result = saas_manager.get_all_subscriptions()
        
        if "error" in result:
            return jsonify(result), 400
            
        return jsonify(result)
    except Exception as e:
        app.logger.error(f"Error in get_all_subscriptions: {str(e)}")
        return jsonify({"error": str(e)}), 500

# Get Subscription Details API
@app.route('/api/subscriptions/<subscription_id>', methods=['GET'])
def get_subscription(subscription_id):
    try:
        saas_manager = get_saas_manager()
        result = saas_manager.get_subscription(subscription_id)
        
        if "error" in result:
            return jsonify(result), 400
            
        return jsonify(result)
    except Exception as e:
        app.logger.error(f"Error in get_subscription: {str(e)}")
        return jsonify({"error": str(e)}), 500

# Activate Subscription API
@app.route('/api/subscriptions/<subscription_id>/activate', methods=['POST'])
def activate_subscription(subscription_id):
    try:
        data = request.json or {}
        plan_id = data.get('plan_id')  # Optional parameter
        
        saas_manager = get_saas_manager()
        result = saas_manager.activate_subscription(subscription_id, plan_id)
        
        if "error" in result:
            return jsonify(result), 400
            
        return jsonify(result)
    except Exception as e:
        app.logger.error(f"Error in activate_subscription: {str(e)}")
        return jsonify({"error": str(e)}), 500

# List Available Plans API
@app.route('/api/subscriptions/<subscription_id>/plans', methods=['GET'])
def list_available_plans(subscription_id):
    try:
        saas_manager = get_saas_manager()
        result = saas_manager.list_available_plans(subscription_id)
        
        if "error" in result:
            return jsonify(result), 400
            
        return jsonify(result)
    except Exception as e:
        app.logger.error(f"Error in list_available_plans: {str(e)}")
        return jsonify({"error": str(e)}), 500

# Change Plan API
@app.route('/api/subscriptions/<subscription_id>/plan', methods=['PATCH'])
def change_plan(subscription_id):
    try:
        data = request.json
        if not data or 'plan_id' not in data:
            return jsonify({"error": "Missing plan_id parameter"}), 400
        
        saas_manager = get_saas_manager()
        result = saas_manager.change_plan(subscription_id, data['plan_id'])
        
        if "error" in result:
            return jsonify(result), 400
            
        return jsonify(result)
    except Exception as e:
        app.logger.error(f"Error in change_plan: {str(e)}")
        return jsonify({"error": str(e)}), 500

# Update Quantity API
@app.route('/api/subscriptions/<subscription_id>/quantity', methods=['PATCH'])
def update_quantity(subscription_id):
    try:
        data = request.json
        if not data or 'quantity' not in data:
            return jsonify({"error": "Missing quantity parameter"}), 400
        
        quantity = data['quantity']
        if not isinstance(quantity, int) or quantity <= 0:
            return jsonify({"error": "Quantity must be a positive integer"}), 400
        
        saas_manager = get_saas_manager()
        result = saas_manager.update_quantity(subscription_id, quantity)
        
        if "error" in result:
            return jsonify(result), 400
            
        return jsonify(result)
    except Exception as e:
        app.logger.error(f"Error in update_quantity: {str(e)}")
        return jsonify({"error": str(e)}), 500

# Cancel Subscription API
@app.route('/api/subscriptions/<subscription_id>', methods=['DELETE'])
def cancel_subscription(subscription_id):
    try:
        saas_manager = get_saas_manager()
        result = saas_manager.cancel_subscription(subscription_id)
        
        if "error" in result:
            return jsonify(result), 400
            
        return jsonify(result)
    except Exception as e:
        app.logger.error(f"Error in cancel_subscription: {str(e)}")
        return jsonify({"error": str(e)}), 500

# Get Operation Status API
@app.route('/api/subscriptions/<subscription_id>/operations/<operation_id>', methods=['GET'])
def get_operation_status(subscription_id, operation_id):
    try:
        saas_manager = get_saas_manager()
        result = saas_manager.get_operation_status(subscription_id, operation_id)
        
        if "error" in result:
            return jsonify(result), 400
            
        return jsonify(result)
    except Exception as e:
        app.logger.error(f"Error in get_operation_status: {str(e)}")
        return jsonify({"error": str(e)}), 500

# List Operations API
@app.route('/api/subscriptions/<subscription_id>/operations', methods=['GET'])
def list_operations(subscription_id):
    try:
        saas_manager = get_saas_manager()
        result = saas_manager.list_operations(subscription_id)
        
        if "error" in result:
            return jsonify(result), 400
            
        return jsonify(result)
    except Exception as e:
        app.logger.error(f"Error in list_operations: {str(e)}")
        return jsonify({"error": str(e)}), 500

# Extract token from URL utility API
@app.route('/api/extract-token', methods=['POST'])
def extract_token_from_url():
    try:
        data = request.json
        if not data or 'url' not in data:
            return jsonify({"error": "Missing URL parameter"}), 400
            
        from urllib.parse import urlparse, parse_qs
        
        parsed_url = urlparse(data['url'])
        query_params = parse_qs(parsed_url.query)
        token = query_params.get('token', [None])[0]
        
        if token:
            return jsonify({"token": token})
        else:
            return jsonify({"error": "No token found in URL"}), 404
    except Exception as e:
        app.logger.error(f"Error in extract_token_from_url: {str(e)}")
        return jsonify({"error": str(e)}), 500

# Health check endpoint
@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "healthy"})

# if __name__ == '__main__':
#     app.run(debug=True, host='0.0.0.0', port=int(os.getenv('PORT', 5000)))