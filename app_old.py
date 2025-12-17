import os
from flask import Flask, request, jsonify
from dotenv import load_dotenv

# ngrok http 5000

load_dotenv()
app = Flask(__name__)

# --- Configuration ---
VERIFY_TOKEN = "my_secret_bot_key_2025"
WEBHOOK_PATH = '/webhook' # Use this in the Meta Dashboard (e.g., https://yourdomain.com/webhook)
# ---------------------

# 1. Webhook Verification Endpoint (Handles GET requests from Meta)
@app.route(WEBHOOK_PATH, methods=['GET'])
def verify_webhook():
    # Parse the query parameters from the request
    mode = request.args.get('hub.mode')
    token = request.args.get('hub.verify_token')
    challenge = request.args.get('hub.challenge')

    print(f"\nVerification Request Received. Mode: {mode}, Token: {token}")

    # Check if a token and mode were sent
    if mode and token:
        # Check the mode and token sent are correct
        if mode == 'subscribe' and token == VERIFY_TOKEN:
            # Respond with the challenge token from the request
            print("✅ Webhook Verified Successfully!")
            return challenge, 200
        else:
            # Not authorized
            print("🚫 Verification failed. Tokens do not match.")
            return jsonify({'status': 'Verification failed'}), 403
    
    print("🚫 Verification failed. Missing mode or token.")
    return jsonify({'status': 'Bad Request'}), 400


# 2. Incoming Message Endpoint (Handles POST requests from Meta)
@app.route(WEBHOOK_PATH, methods=['POST'])
def receive_message():
    data = request.get_json()
    
    # IMPORTANT: Always respond with a 200 status code immediately 
    # to acknowledge receipt of the webhook.
    response = jsonify({'status': 'ok'})
    response.status_code = 200
    
    # --- Message Processing Logic Starts Here ---

    print('\n💬 Incoming Webhook Message Received:')
    print(data) # The raw JSON payload

    # Example check to see if it's a valid WhatsApp message object
    if data and data.get('object') == 'whatsapp_business_account':
        print('--- Processing WhatsApp Message ---')
        # You would typically process the entry[0].changes array here
        # to handle incoming user messages, delivery receipts, etc.
        try:
            message_value = data['entry'][0]['changes'][0]['value']
            if 'messages' in message_value:
                message = message_value['messages'][0]
                from_number = message['from'] # User's WhatsApp ID
                text = message.get('text', {}).get('body', 'Non-text message received')
                print(f"Received message from {from_number}: {text}")
                # **Next step is to send a reply using the Cloud API**
        except Exception as e:
            print(f"Error parsing message payload: {e}")
            
    return response

if __name__ == '__main__':
    # Flask runs on 5000 by default. Use this if running locally.
    app.run(debug=True)
