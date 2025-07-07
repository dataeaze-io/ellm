import json
import psycopg2
from datetime import datetime
from temporalio import activity

# DB configuration
DB_CONFIG = {
    "dbname": "",
    "user": "",
    "password": "", 
    "host": "",
    "port": ""
}

# @activity.defn
async def validate_subscription(subscription_id):
    """
    Check if subscription exists and is active in database.
    
    Args:
        subscription_id: The subscription ID to check
        
    Returns:
        bool: True if valid and active, False otherwise
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        activity.logger.info(f"Validating subscription: {subscription_id}")
        
        # Query to check presence and 'activated' status
        query = """
        SELECT EXISTS (
            SELECT 1
            FROM subscription_details sd
            JOIN user_subscription us ON sd.subscription_id = us.subscription_id
            WHERE sd.subscription_id = %s
              AND sd.status = 'Subscribed'
        )
        """
        cursor.execute(query, (subscription_id,))
        result = cursor.fetchone()[0]

        cursor.close()
        conn.close()

        return result
    except Exception as e:
        activity.logger.error(f"DB error in validate_subscription: {e}")
        return False

@activity.defn
async def store_user_subscription(email_id, subscription_id):
    """
    Store user subscription mapping in database.
    
    Args:
        email_id: User's email ID
        subscription_id: Azure subscription ID
        
    Returns:
        bool: True if stored successfully, False otherwise
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        query = """
            INSERT INTO user_subscription (user_id, subscription_id)
            VALUES (%s, %s)
            ON CONFLICT (user_id, subscription_id)
            DO NOTHING
        """
        cursor.execute(query, (email_id, subscription_id))
        conn.commit()
        
        cursor.close()
        conn.close()
        
        activity.logger.info(f"User subscription mapping stored for {email_id} with subscription {subscription_id}")
        return True
    except Exception as e:
        activity.logger.error(f"Error storing user subscription: {e}")
        return False

@activity.defn
async def store_subscription_details(subscription_id, subscription_data):
    """
    Store subscription details in database.
    
    Args:
        subscription_id: Azure subscription ID
        subscription_data: Full subscription data from Azure
        
    Returns:
        bool: True if stored successfully, False otherwise
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Extract required fields
        offer_id = subscription_data.get("offerId", "")
        username = subscription_data.get("purchaser", "").get("emailId", "")
        plan_id = subscription_data.get("planId", "")
        valid_from_str = subscription_data.get("term", "").get("startDate", "")
        valid_upto_str = subscription_data.get("term", "").get("endDate", "")
        #format valid_from and valid_upto to timestamp in IST zone
        valid_from = datetime.strptime(valid_from_str, "%Y-%m-%dT%H:%M:%SZ") if valid_from_str else None
        valid_upto = datetime.strptime(valid_upto_str, "%Y-%m-%dT%H:%M:%SZ") if valid_upto_str else None
        
        termUnit = subscription_data.get("term", "").get("termUnit", "")
        name = subscription_data.get("name", "")
        status = subscription_data.get("saasSubscriptionStatus", "")
        sub_data = json.dumps(subscription_data)
        
        #update this logic with UPSERT Operation 
        query = """
            INSERT INTO subscription_details (subscription_id, offer_id, name, status, sub_data, username, plan_id, valid_from, valid_upto, term_unit)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (subscription_id)
            DO UPDATE SET
                offer_id = EXCLUDED.offer_id,
                name = EXCLUDED.name,
                status = EXCLUDED.status,
                sub_data = EXCLUDED.sub_data,
                username = EXCLUDED.username,
                plan_id = EXCLUDED.plan_id,
                valid_from = EXCLUDED.valid_from,
                valid_upto = EXCLUDED.valid_upto,
                term_unit = EXCLUDED.term_unit
        """
        cursor.execute(query, (subscription_id, offer_id, name, status, sub_data, username, plan_id, valid_from, valid_upto, termUnit))
        conn.commit()
        
        cursor.close()
        conn.close()
        
        activity.logger.info(f"Subscription details stored for subscription {subscription_id}")
        return True
    except Exception as e:
        activity.logger.error(f"Error storing subscription details: {e}")
        return False

@activity.defn
async def store_plan_details(plan_details):
    """
    Store user subscription mapping in database.
    
    Args:
        email_id: User's email ID
        subscription_id: Azure subscription ID
        
    Returns:
        bool: True if stored successfully, False otherwise
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        plans = plan_details.get("plans", [])
        for plan in plans:
            plan_id = plan["planId"]
            display_name = plan["displayName"]
            has_free_trials = plan["hasFreeTrials"]
            is_price_per_seat = plan["isPricePerSeat"]
            
            # Upsert into plans table
            cursor.execute("""
                INSERT INTO plans (plan_id, display_name, has_free_trials, is_price_per_seat)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (plan_id) DO UPDATE
                SET display_name = EXCLUDED.display_name,
                    has_free_trials = EXCLUDED.has_free_trials,
                    is_price_per_seat = EXCLUDED.is_price_per_seat
            """, (plan_id, display_name, has_free_trials, is_price_per_seat))

            plan_components = plan.get("planComponents", {})
            
            # Recurring Billing Terms
            billing_terms = plan_components.get("recurrentBillingTerms", [])
            if isinstance(billing_terms, list):
                for term in billing_terms:
                    metered_quantity = term.get("meteredQuantityIncluded", [])
                    if isinstance(metered_quantity, list) and metered_quantity:
                        dimension = metered_quantity[0]
                        cursor.execute("""
                            INSERT INTO recurring_billing_terms (plan_id, term_unit, dimension_id, units)
                            VALUES (%s, %s, %s, %s)
                            ON CONFLICT (plan_id, term_unit, dimension_id, units) DO NOTHING
                        """, (
                            plan_id,
                            term.get("termUnit"),
                            dimension.get("dimensionId"),
                            dimension.get("units")
                        ))

            # Metering Dimensions
            metering_dimensions = plan_components.get("meteringDimensions", [])
            if isinstance(metering_dimensions, list):
                for md in metering_dimensions:
                    cursor.execute("""
                        INSERT INTO metering_dimensions (plan_id, dimension_id, price_per_unit, unit_of_measure, display_name)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (plan_id, dimension_id, price_per_unit, unit_of_measure) DO NOTHING
                    """, (
                        plan_id,
                        md.get("id"),
                        md.get("pricePerUnit"),
                        md.get("unitOfMeasure"),
                        md.get("displayName")
                    ))

        conn.commit()
        cursor.close()
        conn.commit()
        
        cursor.close()
        conn.close()
        
        activity.logger.info("All the plan details are maintained in the database")
        return True
    except Exception as e:
        activity.logger.error(f"Error storing user subscription: {e}")
        return False
    
@activity.defn
async def update_subscription_status(subscription_id, subscription_status):
    """
    Store subscription details in database.
    
    Args:
        subscription_id: Azure subscription ID
        subscription_data: Full subscription data from Azure
        
    Returns:
        bool: True if stored successfully, False otherwise
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
                
        #update this logic with UPSERT Operation 
        query = f"UPDATE subscription_details SET status = '{subscription_status}'  WHERE subscription_id = '{subscription_id}'"

        cursor.execute(query)
        conn.commit()
        
        cursor.close()
        conn.close()
        
        activity.logger.info(f"Subscription details stored for subscription {subscription_id}")
        return True
    except Exception as e:
        activity.logger.error(f"Error storing subscription details: {e}")
        return False

@activity.defn
async def update_subscription_plan(subscription_id, plan_id):
    """
    Update plan ID in database.
    
    Args:
        subscription_id: Azure subscription ID
        plan_id: New plan id from Azure
        
    Returns:
        bool: True if stored successfully, False otherwise
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        print(f"Subscription ID: {subscription_id}, Plan ID: {plan_id}")
        
        #update this logic with UPSERT Operation 
        query = f"UPDATE subscription_details SET plan_id = '{plan_id}'  WHERE subscription_id = '{subscription_id}'"
        cursor.execute(query)
        conn.commit()
        
        cursor.close()
        conn.close()
        
        activity.logger.info(f"Plan details updated for subscription {subscription_id}")
        return True
    except Exception as e:
        activity.logger.error(f"Error storing subscription details: {e}")
        return False
    
#write a activity to check whether the user has already taken the trial plan or not
@activity.defn
async def check_trial_plan(email_id, plan_id):
    """
    Check if the user has already taken the trial plan.
    
    Args:
        email_id: User's email ID
        plan_id: Plan ID to check
        
    Returns:
        bool: True if user has taken the trial plan, False otherwise
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        query = f"""
        SELECT EXISTS (
            SELECT 1
            FROM subscription_details sd 
            WHERE sd.username = '{email_id}' AND sd.plan_id = '{plan_id}'
        )
        """
        cursor.execute(query, (email_id, plan_id))
        result = cursor.fetchone()[0]

        cursor.close()
        conn.close()

        return result
    except Exception as e:
        activity.logger.error(f"DB error in check_trial_plan: {e}")
        return False