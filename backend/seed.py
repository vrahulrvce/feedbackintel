"""
Seed script: POST 40 realistic feedback items to the running API,
then trigger the ingestion pipeline to embed them into FAISS.

Usage:
    python seed.py [--url http://localhost:8000]
"""
import asyncio
import sys
import httpx

BASE = sys.argv[2] if len(sys.argv) > 2 and sys.argv[1] == "--url" else "http://localhost:8000"

FEEDBACK = [
    # ── MOBILE CHECKOUT ────────────────────────────────────────────────────
    {"source": "app_store", "content": "The checkout page takes forever to load on iPhone. Gave up after waiting 45 seconds and bought from a competitor instead.", "rating": 1, "category": "checkout", "source_date": "2024-03-15"},
    {"source": "play_store", "content": "Payment fails every single time on Android. Had to switch to desktop just to complete an order. Mobile checkout is completely broken.", "rating": 1, "category": "checkout", "source_date": "2024-03-14"},
    {"source": "g2", "content": "Payment fails 3 out of 4 times on mobile. I just use desktop now and it works fine. The mobile experience is clearly an afterthought.", "rating": 2, "category": "checkout", "source_date": "2024-03-10"},
    {"source": "nps", "content": "Mobile checkout crashes every time I try to add PayPal as a payment method. This has been happening for months with no fix.", "rating": 2, "category": "checkout", "source_date": "2024-03-08"},
    {"source": "app_store", "content": "Why does it ask for my card details every single time? There is no option to save payment information. This is basic functionality.", "rating": 1, "category": "checkout", "source_date": "2024-02-28"},
    {"source": "play_store", "content": "Progress bar disappears mid-checkout. The order is never confirmed but money gets taken from my account. This is terrifying.", "rating": 2, "category": "checkout", "source_date": "2024-03-05"},
    {"source": "support", "content": "I have submitted 3 tickets about checkout errors on Android. All marked resolved but the problem is still there every time I try to buy.", "rating": None, "category": "checkout", "source_date": "2024-03-12"},
    {"source": "app_store", "content": "Checkout used to work fine six months ago. Since the last update it times out constantly. Please revert or fix the new checkout flow.", "rating": 2, "category": "checkout", "source_date": "2024-03-18"},
    {"source": "g2", "content": "The apply coupon field disappears on mobile after I enter the code. The discount never gets applied. Desktop works fine.", "rating": 2, "category": "checkout", "source_date": "2024-03-07"},
    {"source": "capterra", "content": "I really want to love this product but the mobile checkout experience is embarrassing compared to competitors. Losing sales over this.", "rating": 3, "category": "checkout", "source_date": "2024-02-20"},

    # ── ONBOARDING / WEEK 1 CHURN ──────────────────────────────────────────
    {"source": "app_store", "content": "Spent 20 minutes trying to figure out the initial setup. There is no onboarding guide and the tooltips disappear too fast to read.", "rating": 2, "category": "onboarding", "source_date": "2024-03-20"},
    {"source": "g2", "content": "The free trial gives you access to everything but the moment you need a key feature it says upgrade required. This feels deliberately deceptive.", "rating": 2, "category": "onboarding", "source_date": "2024-03-18"},
    {"source": "nps", "content": "The app crashed 4 times in my first hour of use. I deleted it and went back to the competitor. First impressions matter enormously.", "rating": 1, "category": "onboarding", "source_date": "2024-03-14"},
    {"source": "in_app", "content": "I could not figure out where to import my existing data. I spent 30 minutes looking and gave up. The import wizard is nowhere to be found.", "rating": None, "category": "onboarding", "source_date": "2024-03-16"},
    {"source": "twitter", "content": "Why is bulk export locked behind enterprise tier? That is a completely basic feature every competitor includes for free. Hard pass.", "rating": None, "category": "onboarding", "source_date": "2024-03-11"},
    {"source": "support", "content": "First session the app was extremely slow, around 40 seconds per page load. I thought it was broken. New users should not see performance like this.", "rating": None, "category": "onboarding", "source_date": "2024-03-19"},
    {"source": "app_store", "content": "No sample data to explore during the trial. I had no idea how the product worked until I uploaded my own data. Very steep learning curve.", "rating": 2, "category": "onboarding", "source_date": "2024-03-09"},
    {"source": "nps", "content": "I signed up and then had no idea what to do next. The dashboard is blank with no prompts. Churned after 3 days.", "rating": 1, "category": "onboarding", "source_date": "2024-03-22"},
    {"source": "g2", "content": "The onboarding checklist marks items complete even when I have not done them. I thought I was done setting up but half the features were still unconfigured.", "rating": 2, "category": "onboarding", "source_date": "2024-02-25"},
    {"source": "capterra", "content": "Sales promised a 30-minute setup. It took my team 3 days to get basic functionality working. The documentation is outdated and contradictory.", "rating": 2, "category": "onboarding", "source_date": "2024-03-01"},

    # ── FEATURE REQUESTS / LOW NPS ─────────────────────────────────────────
    {"source": "nps", "content": "I need to share reports with clients who do not have accounts. A guest view or read-only shareable link would make this product so much more valuable.", "rating": 3, "category": "features", "source_date": "2024-03-22"},
    {"source": "g2", "content": "The reporting is too basic. I still have to export everything to Excel for any real analysis. Native pivot tables or custom dimensions would save hours each week.", "rating": 3, "category": "features", "source_date": "2024-03-19"},
    {"source": "nps", "content": "No Slack integration means I have to manually check the app for updates. Everything else we use sends notifications to Slack automatically.", "rating": 4, "category": "features", "source_date": "2024-03-17"},
    {"source": "app_store", "content": "Cannot use the app without WiFi at all. I work on trains frequently and need offline read access at minimum. This is a dealbreaker for me.", "rating": 2, "category": "features", "source_date": "2024-03-15"},
    {"source": "g2", "content": "If you provided a public API I could build the integrations I need myself. Right now I am completely stuck waiting on your product roadmap.", "rating": 3, "category": "features", "source_date": "2024-03-13"},
    {"source": "nps", "content": "Team permissions are completely all-or-nothing. I want some members to view and comment but not edit. Basic role management is missing.", "rating": 2, "category": "features", "source_date": "2024-03-10"},
    {"source": "twitter", "content": "Every competitor has a mobile app. Accessing this on mobile browser is painful. When is the native app coming?", "rating": None, "category": "features", "source_date": "2024-03-08"},
    {"source": "capterra", "content": "The search functionality is really weak. I cannot search within the content of records, only by title. For a data platform this is a serious gap.", "rating": 3, "category": "features", "source_date": "2024-03-06"},
    {"source": "nps", "content": "Would love version history for documents. We have accidentally overwritten work multiple times with no way to recover it.", "rating": 3, "category": "features", "source_date": "2024-03-04"},
    {"source": "g2", "content": "No multi-language support is a real problem for our international team. We need at least Spanish and French UI options to onboard our European colleagues.", "rating": 3, "category": "features", "source_date": "2024-02-28"},

    # ── POSITIVE / HIGH NPS ────────────────────────────────────────────────
    {"source": "g2", "content": "The analytics dashboard is genuinely excellent. I can see exactly what I need without digging through menus. Best in class for reporting clarity.", "rating": 5, "category": "product", "source_date": "2024-03-21"},
    {"source": "app_store", "content": "Customer support is incredibly responsive. Had an issue at 11pm and got a real answer in 20 minutes. The team actually cares.", "rating": 5, "category": "support", "source_date": "2024-03-19"},
    {"source": "nps", "content": "Migrated from a competitor 6 months ago and have not looked back. The workflow automation saves my team at least 4 hours per week.", "rating": 9, "category": "product", "source_date": "2024-03-17"},
    {"source": "capterra", "content": "The integrations with our existing stack were dead simple. Connected to Salesforce and HubSpot in under an hour. Worked perfectly out of the box.", "rating": 5, "category": "integrations", "source_date": "2024-03-15"},
    {"source": "in_app", "content": "The new bulk import feature is fantastic. What used to take half a day now takes 10 minutes. Huge productivity win for my whole team.", "rating": None, "category": "product", "source_date": "2024-03-13"},
    {"source": "app_store", "content": "Exactly what I needed. Clean interface, fast, does what it promises. Rare to find software this focused and well-executed.", "rating": 5, "category": "product", "source_date": "2024-03-11"},
    {"source": "twitter", "content": "Just tried the new dashboard feature and it is genuinely impressive. The team has clearly been listening to feedback. Keep it up.", "rating": None, "category": "product", "source_date": "2024-03-09"},
    {"source": "g2", "content": "Pricing is very fair for what you get. We evaluated 6 competitors and this gave the best value by a wide margin for a team our size.", "rating": 5, "category": "pricing", "source_date": "2024-03-07"},
    {"source": "nps", "content": "We rolled this out to 200 users with almost zero training required. The UX is so intuitive our team adopted it immediately.", "rating": 9, "category": "product", "source_date": "2024-03-05"},
    {"source": "support", "content": "The documentation has improved so much in the last few months. Found answers to everything I needed without having to open a ticket.", "rating": None, "category": "support", "source_date": "2024-03-03"},
]


async def seed():
    async with httpx.AsyncClient(base_url=BASE, timeout=30.0) as client:
        print(f"Seeding {len(FEEDBACK)} feedback items to {BASE} ...")
        r = await client.post("/feedback/bulk", json={"items": FEEDBACK})
        r.raise_for_status()
        result = r.json()
        print(f"  Ingested: {result['ingested']} items")

        print("Running ingestion pipeline (embedding into FAISS) ...")
        r = await client.post("/feedback/pipeline/run", timeout=300.0)
        r.raise_for_status()
        result = r.json()
        print(f"  Processed: {result['processed']} items, total indexed: {result['total_indexed']}")

        r = await client.get("/health")
        print(f"  Health: {r.json()}")
        print("Done. The API is ready for insight queries.")


asyncio.run(seed())
