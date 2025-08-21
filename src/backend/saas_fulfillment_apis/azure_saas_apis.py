from flask import Flask, request, jsonify
from dynaconf import Dynaconf
from src.backend.saas_fulfillment_apis.azure_saas_manager import DzAzureSaaSManager
from urllib.parse import urlparse, parse_qs
from functools import wraps
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger


config_file = "/home/azureuser/config/on_premise_config.toml"
secret_config_file = "/home/azureuser/config/.secrets.toml"

# Create Flask app
cfg = Dynaconf(settings_files=[config_file,secret_config_file])

saas_manager = DzAzureSaaSManager(cfg=cfg, session=None, app=Flask(__name__))
app = saas_manager.app

# Initialize the AzureSaaSManager with environment variables
def get_saas_manager():
    return DzAzureSaaSManager(cfg=cfg, app=app)

def saas_api_handler(route_path, methods=['GET'], endpoint=None):
    """
    Decorator to handle common SaaS API patterns
    
    Args:
        route_path: Flask route path
        methods: HTTP methods list
        endpoint: Optional explicit endpoint name
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                saas_manager = get_saas_manager()
                result = func(saas_manager, *args, **kwargs)
                
                if "error" in result:
                    return jsonify(result), 400
                    
                return jsonify(result)
            except Exception as e:
                logger.bind(phase="saas_fulfillment_apis").error(f"Error in {func.__name__}: {str(e)}")
                return jsonify({"error": str(e)}), 500
        
        # Use explicit endpoint or function name
        endpoint_name = endpoint or func.__name__
        return app.route(route_path, methods=methods, endpoint=endpoint_name)(wrapper)
    
    return decorator

@app.errorhandler(Exception)
def handle_exception(e):
    logger.bind(phase="saas_fulfillment_apis").error(f"Unexpected error: {str(e)}")
    return jsonify({
        "error": "An unexpected error occurred",
        "message": str(e)
    }), 500

# Token Resolution API
@saas_api_handler('/api/resolve-token', methods=['POST'])
def resolve_token(saas_manager):
    data = request.json
    if not data or 'token' not in data:
        return jsonify({"error": "Missing token parameter"}), 400
    
    return saas_manager.resolve_token(data['token'])

# Get All Subscriptions API
@saas_api_handler('/api/subscriptions', methods=['GET'], endpoint='get_all_subs')
def get_all_subscriptions(saas_manager):
    return saas_manager.get_all_subscriptions()

# Get Subscription Details API
@saas_api_handler('/api/subscriptions/<subscription_id>', methods=['GET'], endpoint='get_sub_details')
def get_subscription(saas_manager, subscription_id):
    return saas_manager.get_subscription(subscription_id)

# Activate Subscription API
@saas_api_handler('/api/subscriptions/<subscription_id>/activate', methods=['POST'], endpoint='activate_sub')
def activate_subscription(saas_manager, subscription_id):
    data = request.json or {}
    plan_id = data.get('plan_id')  # Optional parameter
    return saas_manager.activate_subscription(subscription_id, plan_id)

# List Available Plans API
@saas_api_handler('/api/subscriptions/<subscription_id>/plans', methods=['GET'], endpoint='list_plans')
def list_available_plans(saas_manager, subscription_id):
    return saas_manager.list_available_plans(subscription_id)

# Change Plan API
@saas_api_handler('/api/subscriptions/<subscription_id>/plan', methods=['PATCH'], endpoint='change_sub_plan')
def change_plan(saas_manager, subscription_id):
    data = request.json
    if not data or 'plan_id' not in data:
        return jsonify({"error": "Missing plan_id parameter"}), 400
    
    return saas_manager.change_plan(subscription_id, data['plan_id'])

# Update Quantity API
@saas_api_handler('/api/subscriptions/<subscription_id>/quantity', methods=['PATCH'], endpoint='update_sub_qty')
def update_quantity(saas_manager, subscription_id):
    data = request.json
    if not data or 'quantity' not in data:
        return jsonify({"error": "Missing quantity parameter"}), 400
    
    quantity = data['quantity']
    if not isinstance(quantity, int) or quantity <= 0:
        return jsonify({"error": "Quantity must be a positive integer"}), 400
    
    return saas_manager.update_quantity(subscription_id, quantity)

# Cancel Subscription API
@saas_api_handler('/api/subscriptions/<subscription_id>', methods=['DELETE'], endpoint='cancel_sub')
def cancel_subscription(saas_manager, subscription_id):
    return saas_manager.cancel_subscription(subscription_id)

# Get Operation Status API
@saas_api_handler('/api/subscriptions/<subscription_id>/operations/<operation_id>', methods=['GET'], endpoint='get_op_status')
def get_operation_status(saas_manager, subscription_id, operation_id):
    return saas_manager.get_operation_status(subscription_id, operation_id)

# List Operations API
@saas_api_handler('/api/subscriptions/<subscription_id>/operations', methods=['GET'], endpoint='list_ops')
def list_operations(saas_manager, subscription_id):
    return saas_manager.list_operations(subscription_id)

# Extract token from URL utility API - This doesn't use saas_manager, so keep original
@app.route('/api/extract-token', methods=['POST'])
def extract_token_from_url():
    try:
        data = request.json
        if not data or 'url' not in data:
            return jsonify({"error": "Missing URL parameter"}), 400
        
        parsed_url = urlparse(data['url'])
        query_params = parse_qs(parsed_url.query)
        token = query_params.get('token', [None])[0]
        
        if token:
            return jsonify({"token": token})
        else:
            return jsonify({"error": "No token found in URL"}), 404
    except Exception as e:
        logger.bind(phase="saas_fulfillment_apis").error(f"Error in extract_token_from_url: {str(e)}")
        return jsonify({"error": str(e)}), 500

# Health check endpoint
@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "healthy"})

# if __name__ == '__main__':
#     app.run(debug=True, host='0.0.0.0', port=int(os.getenv('PORT', 5000)))