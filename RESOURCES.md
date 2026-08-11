# WhatsApp Financial Tracker — Resources

## Knowledge

- [WhatsApp Cloud API Documentation — Meta for Developers](https://developers.facebook.com/docs/whatsapp/cloud-api)
  Official Meta docs: setup, webhooks, message formats, rate limits. The primary reference for every integration question.

- [WhatsApp Cloud API Get Started Guide](https://developers.facebook.com/docs/whatsapp/cloud-api/get-started)
  Step-by-step: create a Meta app, configure webhooks, send a test message. Use for: initial WhatsApp setup.

- [Cloud Run Quickstart (Python) — Google Cloud](https://cloud.google.com/run/docs/quickstarts/build-and-deploy/deploy-python-service)
  Deploy a Python Flask app to Cloud Run from source code in a single command. Use for: deploying the webhook handler.

- [Supabase Python Quickstart — Supabase](https://supabase.com/docs/reference/python/start)
  Connect a Python app to Supabase PostgreSQL, query with the client library. Use for: database integration.

- [ngrok Documentation](https://ngrok.com/docs)
  Expose a local server to the internet for webhook testing. Essential for developing the WhatsApp webhook locally.

- [Twilio WhatsApp API Docs](https://www.twilio.com/docs/whatsapp)
  Alternative: use Twilio as a BSP on top of WhatsApp. Adds a middleman but simplifies message handling and provides a sandbox. Use for: evaluating the direct-vs-BSP tradeoff.

## Wisdom (Communities)

- [WhatsApp Business API Developer Community — Meta](https://developers.facebook.com/community?sort=trending&category=766772797555412)
  Official Meta forum for WhatsApp API developers. Use for: webhook debugging, policy questions, rate-limit issues.

- [r/GoogleCloud](https://reddit.com/r/googlecloud)
  Active subreddit for Google Cloud users. Good for Cloud Run deployment troubleshooting.

- [r/Supabase](https://reddit.com/r/Supabase)
  Supabase community. Use for: schema design questions, client library issues.

## Gaps

- No single end-to-end tutorial exists that covers WhatsApp Cloud API + Cloud Run + Supabase + Python as one stack. This workspace will fill that gap.
- WhatsApp Cloud API conversation-based pricing for Southeast Asia markets needs direct verification at setup time.
