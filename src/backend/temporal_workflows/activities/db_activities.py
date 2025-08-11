import json
from datetime import datetime
from temporalio import activity

class DbActivities:
    """Database Activities class to handle database operations"""
    
    def __init__(self, cfg, user_db):
        """
        Initialize Database Activities with configuration and database handler
        
        Args:
            cfg: Configuration object
            user_db: Database handler object with execute_query method
        """
        self.cfg = cfg
        self.user_db = user_db

    @activity.defn
    async def store_user_subscription(self, email_id, subscription_id):
        """
        Store user subscription mapping in database.
        
        Args:
            email_id: User's email ID
            subscription_id: Azure subscription ID
            
        Returns:
            bool: True if stored successfully, False otherwise
        """
        try:
            query = """
                INSERT INTO user_subscription (user_id, subscription_id)
                VALUES (:email_id, :subscription_id)
                ON CONFLICT (user_id, subscription_id)
                DO NOTHING
            """
            
            self.user_db.execute_query(query, {
                "email_id": email_id,
                "subscription_id": subscription_id
            })
            
            activity.logger.info(f"User subscription mapping stored for {email_id} with subscription {subscription_id}")
            return True
        except Exception as e:
            activity.logger.error(f"Error storing user subscription: {e}")
            return False

    @activity.defn
    async def store_subscription_details(self, subscription_id, subscription_data):
        """
        Store subscription details in database.
        
        Args:
            subscription_id: Azure subscription ID
            subscription_data: Full subscription data from Azure
            
        Returns:
            bool: True if stored successfully, False otherwise
        """
        try:
            # Extract required fields
            offer_id = subscription_data.get("offerId", "")
            username = subscription_data.get("purchaser", {}).get("emailId", "")
            plan_id = subscription_data.get("planId", "")
            valid_from_str = subscription_data.get("term", {}).get("startDate", "")
            valid_upto_str = subscription_data.get("term", {}).get("endDate", "")
            
            # Format valid_from and valid_upto to timestamp
            valid_from = datetime.strptime(valid_from_str, "%Y-%m-%dT%H:%M:%SZ") if valid_from_str else None
            valid_upto = datetime.strptime(valid_upto_str, "%Y-%m-%dT%H:%M:%SZ") if valid_upto_str else None
            
            termUnit = subscription_data.get("term", {}).get("termUnit", "")
            name = subscription_data.get("name", "")
            status = subscription_data.get("saasSubscriptionStatus", "")
            sub_data = json.dumps(subscription_data)
            
            # UPSERT operation
            query = """
                INSERT INTO subscription_details (subscription_id, offer_id, name, status, sub_data, username, plan_id, valid_from, valid_upto, term_unit)
                VALUES (:subscription_id, :offer_id, :name, :status, :sub_data, :username, :plan_id, :valid_from, :valid_upto, :term_unit)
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
            
            self.user_db.execute_query(query, {
                "subscription_id": subscription_id,
                "offer_id": offer_id,
                "name": name,
                "status": status,
                "sub_data": sub_data,
                "username": username,
                "plan_id": plan_id,
                "valid_from": valid_from,
                "valid_upto": valid_upto,
                "term_unit": termUnit
            })
            
            activity.logger.info(f"Subscription details stored for subscription {subscription_id}")
            return True
        except Exception as e:
            activity.logger.error(f"Error storing subscription details: {e}")
            return False

    @activity.defn
    async def store_plan_details(self, plan_details):
        """
        Store plan details in database.
        
        Args:
            plan_details: Plan details from Azure
            
        Returns:
            bool: True if stored successfully, False otherwise
        """
        try:
            plans = plan_details.get("plans", [])
            
            for plan in plans:
                plan_id = plan["planId"]
                display_name = plan["displayName"]
                has_free_trials = plan["hasFreeTrials"]
                is_price_per_seat = plan["isPricePerSeat"]
                
                # Upsert into plans table
                plan_query = """
                    INSERT INTO plans (plan_id, display_name, has_free_trials, is_price_per_seat)
                    VALUES (:plan_id, :display_name, :has_free_trials, :is_price_per_seat)
                    ON CONFLICT (plan_id) DO UPDATE
                    SET display_name = EXCLUDED.display_name,
                        has_free_trials = EXCLUDED.has_free_trials,
                        is_price_per_seat = EXCLUDED.is_price_per_seat
                """
                
                self.user_db.execute_query(plan_query, {
                    "plan_id": plan_id,
                    "display_name": display_name,
                    "has_free_trials": has_free_trials,
                    "is_price_per_seat": is_price_per_seat
                })

                plan_components = plan.get("planComponents", {})
                
                # Recurring Billing Terms
                billing_terms = plan_components.get("recurrentBillingTerms", [])
                if isinstance(billing_terms, list):
                    for term in billing_terms:
                        metered_quantity = term.get("meteredQuantityIncluded", [])
                        if isinstance(metered_quantity, list) and metered_quantity:
                            dimension = metered_quantity[0]
                            
                            billing_query = """
                                INSERT INTO recurring_billing_terms (plan_id, term_unit, dimension_id, units)
                                VALUES (:plan_id, :term_unit, :dimension_id, :units)
                                ON CONFLICT (plan_id, term_unit, dimension_id, units) DO NOTHING
                            """
                            
                            self.user_db.execute_query(billing_query, {
                                "plan_id": plan_id,
                                "term_unit": term.get("termUnit"),
                                "dimension_id": dimension.get("dimensionId"),
                                "units": dimension.get("units")
                            })

                # Metering Dimensions
                metering_dimensions = plan_components.get("meteringDimensions", [])
                if isinstance(metering_dimensions, list):
                    for md in metering_dimensions:
                        metering_query = """
                            INSERT INTO metering_dimensions (plan_id, dimension_id, price_per_unit, unit_of_measure, display_name)
                            VALUES (:plan_id, :dimension_id, :price_per_unit, :unit_of_measure, :display_name)
                            ON CONFLICT (plan_id, dimension_id, price_per_unit, unit_of_measure) DO NOTHING
                        """
                        
                        self.user_db.execute_query(metering_query, {
                            "plan_id": plan_id,
                            "dimension_id": md.get("id"),
                            "price_per_unit": md.get("pricePerUnit"),
                            "unit_of_measure": md.get("unitOfMeasure"),
                            "display_name": md.get("displayName")
                        })
            
            activity.logger.info("All the plan details are maintained in the database")
            return True
        except Exception as e:
            activity.logger.error(f"Error storing plan details: {e}")
            return False
    
    @activity.defn
    async def update_subscription_status(self, subscription_id, subscription_status):
        """
        Update subscription status in database.
        
        Args:
            subscription_id: Azure subscription ID
            subscription_status: New subscription status
            
        Returns:
            bool: True if updated successfully, False otherwise
        """
        try:
            query = """
                UPDATE subscription_details 
                SET status = :subscription_status  
                WHERE subscription_id = :subscription_id
            """
            
            self.user_db.execute_query(query, {
                "subscription_status": subscription_status,
                "subscription_id": subscription_id
            })
            
            activity.logger.info(f"Subscription status updated for subscription {subscription_id}")
            return True
        except Exception as e:
            activity.logger.error(f"Error updating subscription status: {e}")
            return False

    @activity.defn
    async def update_subscription_plan(self, subscription_id, plan_id):
        """
        Update plan ID in database.
        
        Args:
            subscription_id: Azure subscription ID
            plan_id: New plan id from Azure
            
        Returns:
            bool: True if updated successfully, False otherwise
        """
        try:
            activity.logger.info(f"Updating plan for Subscription ID: {subscription_id}, Plan ID: {plan_id}")
            
            query = """
                UPDATE subscription_details 
                SET plan_id = :plan_id  
                WHERE subscription_id = :subscription_id
            """
            
            self.user_db.execute_query(query, {
                "plan_id": plan_id,
                "subscription_id": subscription_id
            })
            
            activity.logger.info(f"Plan details updated for subscription {subscription_id}")
            return True
        except Exception as e:
            activity.logger.error(f"Error updating subscription plan: {e}")
            return False
    
    @activity.defn
    async def check_trial_plan(self, email_id, plan_id):
        """
        Check if the user has already taken the trial plan.
        
        Args:
            email_id: User's email ID
            plan_id: Plan ID to check
            
        Returns:
            bool: True if user has taken the trial plan, False otherwise
        """
        try:
            query = """
                SELECT EXISTS (
                    SELECT 1
                    FROM subscription_details sd 
                    WHERE sd.username = :email_id AND sd.plan_id = :plan_id
                )
            """
            
            result = self.user_db.execute_query(query, {
                "email_id": email_id,
                "plan_id": plan_id
            })
            
            # Assuming execute_query returns result rows
            has_trial = result[0][0] if result and len(result) > 0 else False
            
            activity.logger.info(f"Trial plan check for {email_id}: {has_trial}")
            return has_trial
            
        except Exception as e:
            activity.logger.error(f"DB error in check_trial_plan: {e}")
            return False


    # Standalone utility function (not activity)
    async def validate_subscription_exist(self,subscription_id):
        """
        Check if subscription exists and is active in database.
        
        Args:
            subscription_id: The subscription ID to check
            user_db: Database handler object
            
        Returns:
            bool: True if valid and active, False otherwise
        """
        try:
            activity.logger.info(f"Validating subscription: {subscription_id}")
            
            # Query to check presence and 'activated' status
            query = """
            SELECT EXISTS (
                SELECT 1
                FROM subscription_details sd
                JOIN user_subscription us ON sd.subscription_id = us.subscription_id
                WHERE sd.subscription_id = :subscription_id
                AND sd.status = 'Subscribed'
            )
            """
            
            result = self.user_db.execute_query(query, {"subscription_id": subscription_id})
            
            # Assuming execute_query returns result rows
            is_valid = result[0][0] if result and len(result) > 0 else False
            
            return is_valid
        except Exception as e:
            activity.logger.error(f"DB error in validate_subscription exist : {e}")
            return False