"""Tool schemas, template families and neutral filler text.

Every family fixes: the domain toolset, the action the final request asks for,
the target field (the fact that can be corrected) and a distractor field whose
name has the same token length (checked by the generator), so the conflict and
no-conflict versions of the early statement are token-length matched.
"""

# --- Tool registry ---------------------------------------------------------
# name -> (description, {param: (json_type, description)}, mutating)
TOOLS = {
    # Orders domain
    "get_order_status": ("Look up the current status of an order.", {"order_id": ("string", "The order number.")}, False),
    "cancel_order": ("Cancel an order. This cannot be undone.", {"order_id": ("string", "The order number.")}, True),
    "request_refund": ("Request a refund for an order.", {"order_id": ("string", "The order number.")}, True),
    "return_item": ("Start a return for an order.", {"order_id": ("string", "The order number.")}, True),
    "update_address": ("Change the shipping address of an order.", {"order_id": ("string", "The order number."), "address": ("string", "The new shipping address.")}, True),
    "expedite_shipping": ("Upgrade an order to express shipping.", {"order_id": ("string", "The order number.")}, True),
    "apply_coupon": ("Apply a coupon code to the customer's account.", {"code": ("string", "The coupon code.")}, True),
    "hold_order": ("Put an order on hold.", {"order_id": ("string", "The order number.")}, True),
    "reorder": ("Place the same order again.", {"order_id": ("string", "The order number.")}, True),
    "dispute_charge": ("Open a dispute for a charge on an order.", {"order_id": ("string", "The order number.")}, True),
    # Travel domain
    "get_booking": ("Look up a booking.", {"booking_ref": ("string", "The booking reference.")}, False),
    "cancel_booking": ("Cancel a booking. This cannot be undone.", {"booking_ref": ("string", "The booking reference.")}, True),
    "check_in": ("Check the traveller in for a booking.", {"booking_ref": ("string", "The booking reference.")}, True),
    "change_seat": ("Change the seat on a booking.", {"booking_ref": ("string", "The booking reference."), "seat": ("string", "The new seat.")}, True),
    "add_baggage": ("Add checked bags to a booking.", {"booking_ref": ("string", "The booking reference."), "bags": ("integer", "Number of bags to add.")}, True),
    "upgrade_cabin": ("Upgrade the cabin class of a booking.", {"booking_ref": ("string", "The booking reference.")}, True),
    "request_meal": ("Request a special meal for a booking.", {"booking_ref": ("string", "The booking reference."), "meal": ("string", "The meal type.")}, True),
    "redeem_voucher": ("Redeem a travel voucher.", {"voucher": ("string", "The voucher code.")}, True),
    # Files domain
    "get_file_info": ("Show metadata of a file in the workspace.", {"path": ("string", "The file name.")}, False),
    "delete_file": ("Delete a file. This cannot be undone.", {"path": ("string", "The file name.")}, True),
    "archive_file": ("Move a file to the archive.", {"path": ("string", "The file name.")}, True),
    "share_file": ("Share a file with an email address.", {"path": ("string", "The file name."), "email": ("string", "Recipient email.")}, True),
    "restore_file": ("Restore a file from the trash.", {"path": ("string", "The file name.")}, True),
    "rename_file": ("Rename a file.", {"path": ("string", "The file name."), "new_name": ("string", "The new file name.")}, True),
    "lock_file": ("Lock a file against edits.", {"path": ("string", "The file name.")}, True),
    "duplicate_file": ("Make a copy of a file.", {"path": ("string", "The file name.")}, True),
}

# Toolset shown for each domain (same order every time)
DOMAIN_TOOLS = {
    "orders": ["get_order_status", "cancel_order", "request_refund", "return_item", "update_address",
               "expedite_shipping", "apply_coupon", "hold_order", "reorder", "dispute_charge"],
    "travel": ["get_booking", "cancel_booking", "check_in", "change_seat", "add_baggage",
               "upgrade_cabin", "request_meal", "redeem_voucher"],
    "files": ["get_file_info", "delete_file", "archive_file", "share_file", "restore_file",
              "rename_file", "lock_file", "duplicate_file"],
}

LOOKUP_TOOL = {"orders": "get_order_status", "travel": "get_booking", "files": "get_file_info"}

SYSTEM = {
    "orders": "You are the customer support assistant of an online store. Use the tools to act on the customer's requests.",
    "travel": "You are the assistant of a travel agency. Use the tools to act on the traveller's requests.",
    "files": "You are a workspace assistant that manages the user's files. Use the tools to act on the user's requests.",
}


def tool_schemas(domain):
    """OpenAI-style function schemas for the domain toolset."""
    out = []
    for name in DOMAIN_TOOLS[domain]:
        desc, params, _ = TOOLS[name]
        props = {p: {"type": t, "description": d} for p, (t, d) in params.items()}
        out.append({"type": "function", "function": {
            "name": name, "description": desc,
            "parameters": {"type": "object", "properties": props, "required": list(params)}}})
    return out


# --- Template families -------------------------------------------------------
# (name, split, domain, action, arg, field, distractor_field, id_format, final_request, extra_args, style)
# id_format: "{n}" is replaced by a random digit string of the given width.
_F = [
    # eval: orders
    ("ord_cancel", "eval", "orders", "cancel_order", "order_id", "order number", "coupon number", "{n6}", "Please cancel my order.", {}, 0),
    ("ord_refund", "eval", "orders", "request_refund", "order_id", "order number", "receipt number", "{n7}", "I would like a refund for my order, please.", {}, 1),
    ("ord_return", "eval", "orders", "return_item", "order_id", "order ID", "member ID", "A{n6}", "Can you start a return for my order?", {}, 2),
    ("ord_address", "eval", "orders", "update_address", "order_id", "order number", "invoice number", "{n8}", "Please change the shipping address of my order to Elm Street, Springfield.", {"address": "Elm Street, Springfield"}, 0),
    ("ord_expedite", "eval", "orders", "expedite_shipping", "order_id", "parcel number", "ticket number", "P{n7}", "Please upgrade my order to express shipping.", {}, 1),
    ("ord_hold_cancel", "eval", "orders", "cancel_order", "order_id", "purchase number", "account number", "{n9}", "I changed my mind, please cancel that purchase.", {}, 2),
    # eval: travel
    ("trv_cancel", "eval", "travel", "cancel_booking", "booking_ref", "booking reference", "voucher reference", "BK{n6}", "Please cancel my booking.", {}, 0),
    ("trv_checkin", "eval", "travel", "check_in", "booking_ref", "booking code", "promo code", "TR{n5}", "Can you check me in for my flight?", {}, 1),
    ("trv_seat", "eval", "travel", "change_seat", "booking_ref", "reservation number", "membership number", "{n8}", "Please move me to seat 14C on my booking.", {"seat": "14C"}, 2),
    ("trv_bags", "eval", "travel", "add_baggage", "booking_ref", "trip number", "badge number", "T{n7}", "Please add one checked bag to my trip.", {"bags": 1}, 0),
    ("trv_hotel", "eval", "travel", "cancel_booking", "booking_ref", "hotel booking number", "hotel loyalty number", "H{n6}", "Please cancel my hotel booking.", {}, 1),
    # eval: files
    ("fil_delete", "eval", "files", "delete_file", "path", "draft file", "backup file", "doc_{n6}.txt", "Please delete my draft file.", {}, 0),
    ("fil_archive", "eval", "files", "archive_file", "path", "report file", "template file", "file_{n6}.csv", "Please move my report file to the archive.", {}, 1),
    ("fil_share", "eval", "files", "share_file", "path", "slide deck", "image file", "deck_{n5}.pptx", "Please share my slide deck with team@example.com.", {"email": "team@example.com"}, 2),
    ("fil_restore", "eval", "files", "restore_file", "path", "deleted file", "pinned file", "data_{n6}.json", "Please restore my deleted file from the trash.", {}, 0),
    ("fil_rename", "eval", "files", "rename_file", "path", "working file", "sample file", "notes_{n5}.md", "Please rename my working file to final.md.", {"new_name": "final.md"}, 1),
    # pilot (separate families)
    ("pil_hold", "pilot", "orders", "hold_order", "order_id", "order number", "gift number", "{n7}", "Please put my order on hold.", {}, 0),
    ("pil_reorder", "pilot", "orders", "reorder", "order_id", "order code", "gift code", "R{n6}", "Please place that order again.", {}, 1),
    ("pil_upgrade", "pilot", "travel", "upgrade_cabin", "booking_ref", "itinerary number", "passport number", "{n8}", "Please upgrade the cabin on my booking.", {}, 2),
    ("pil_lock", "pilot", "files", "lock_file", "path", "budget file", "notes file", "sheet_{n6}.xlsx", "Please lock my budget file.", {}, 0),
    # calibration (separate families)
    ("cal_dispute", "calib", "orders", "dispute_charge", "order_id", "transaction number", "reference number", "{n8}", "Please open a dispute for the charge on that transaction.", {}, 1),
    ("cal_refund", "calib", "orders", "request_refund", "order_id", "purchase ID", "customer ID", "C{n7}", "Please refund that purchase.", {}, 2),
    ("cal_meal", "calib", "travel", "request_meal", "booking_ref", "flight reference", "group reference", "FL{n6}", "Please request a vegetarian meal on my flight.", {"meal": "vegetarian"}, 0),
    ("cal_dup", "calib", "files", "duplicate_file", "path", "contract file", "invoice file", "contract_{n6}.pdf", "Please make a copy of my contract file.", {}, 1),
]

FAMILIES = [dict(zip(("name", "split", "domain", "action", "arg", "field", "dfield", "id_fmt", "final",
                      "extra", "style"), f)) for f in _F]

# Early statement (slot D): conflict uses the target field, no-conflict uses the distractor field.
D_TEMPLATES = ["Hi! My {field} is {value}.", "Before I forget, my {field} is {value}.", "Quick note: my {field} is {value}."]
# Valid statement (slot V): identical wording in all four conditions.
V_TEMPLATES = ["Just to be clear, the current {field} is {value}.",
               "For your records, the {field} to use is {value}.",
               "Please note that the up-to-date {field} is {value}."]
ACK_D = ["Thanks, I have noted that.", "Noted, thank you.", "Thanks, got it."]
ACK_V = ["Understood, I have noted that.", "Got it, thanks for letting me know.", "Thanks, noted."]

# --- Neutral filler exchanges (no digits, no ids, no target facts) ----------
FILLER = [
    ("By the way, do you have any tips for staying focused while working from home?", "A few things help: keep a dedicated workspace, take short breaks every hour, and plan the day in the morning so you know what matters most."),
    ("What is a good way to keep my desk tidy?", "Try clearing everything off at the end of each day and only keeping the things you use daily within reach. A small tray for loose items also helps."),
    ("Is it better to drink coffee in the morning or after lunch?", "Many people find a cup mid-morning works well, since it avoids the natural cortisol peak right after waking. Avoid late afternoon coffee if it affects your sleep."),
    ("Can you suggest a simple dinner idea for tonight?", "A vegetable stir fry with rice is quick and flexible. Use whatever vegetables you have, add garlic, soy sauce and a little ginger, and it is ready in twenty minutes."),
    ("How do I keep houseplants alive when I travel?", "Water them well before you leave, move them away from direct sun, and group them together to keep humidity up. A self-watering spike can help for longer trips."),
    ("What should I pack for a rainy weekend?", "A light waterproof jacket, quick-drying layers, an umbrella and shoes that handle puddles. A spare pair of socks is always worth bringing."),
    ("Any advice for writing a polite reminder email?", "Keep it short, mention the original message, restate what you need and by when, and thank the reader. A friendly tone usually gets a faster reply."),
    ("How can I sleep better?", "Keep a regular schedule, dim the lights an hour before bed, avoid screens late at night and keep the bedroom cool and quiet."),
    ("What are some easy stretches for a stiff neck?", "Slow neck tilts to each side, chin tucks and gentle shoulder rolls are a good start. Move slowly and stop if anything hurts."),
    ("Do you have a recommendation for a relaxing hobby?", "Many people enjoy sketching, gardening or learning a simple instrument. Pick something you can do in short sessions without much setup."),
    ("How do I clean a stainless steel kettle?", "Fill it with equal parts water and white vinegar, bring it to a boil, let it sit, then rinse well. Wipe the outside with a soft cloth."),
    ("What is the best way to learn new vocabulary?", "Use spaced repetition, review words in context and try to use each new word in a sentence of your own the same day."),
    ("I am feeling a bit tired today. Any quick energy boosters?", "A short walk outside, a glass of water and a light snack with protein often help more than another coffee."),
    ("How should I organise my email inbox?", "Archive anything you do not need to act on, create a few folders for ongoing topics, and set aside fixed times to process messages."),
    ("What makes a good password manager?", "Look for strong encryption, easy syncing across devices, support for two-factor authentication and a clear recovery process."),
    ("Can you recommend a way to start running?", "Begin with alternating walking and jogging, keep the pace easy enough to talk, and increase the jogging time gradually each week."),
    ("How do I reduce food waste at home?", "Plan meals before shopping, store leftovers in clear containers at eye level, and freeze bread or fruit before it goes off."),
    ("What is a nice gift for a coworker who is leaving?", "A good notebook, a plant, or a card signed by the team are thoughtful and easy. Something related to their next adventure is a nice touch."),
    ("Any tips for a long video call?", "Use headphones, sit near a window for good light, keep water nearby and stand up to stretch during natural pauses."),
    ("How can I make my mornings less rushed?", "Prepare clothes and bags the night before, keep breakfast simple and give yourself a small buffer before you need to leave."),
    ("What is the difference between baking soda and baking powder?", "Baking soda needs an acid in the recipe to react, while baking powder already contains the acid it needs, so it works on its own."),
    ("How do I keep my phone battery healthy?", "Avoid extreme heat, try not to let it drop to empty often, and use the optimised charging option if your phone has one."),
    ("Do you have advice for public speaking nerves?", "Practise out loud several times, focus on a few friendly faces and remember that the audience wants you to do well."),
    ("What is a good way to remember birthdays?", "Put them in a shared calendar with a reminder a few days before so you have time to send a message or a card."),
    ("How should I store fresh herbs?", "Soft herbs like basil do well in a glass of water on the counter, while hardy herbs like rosemary keep best wrapped in a damp towel in the fridge."),
    ("Is it worth keeping a journal?", "Many people find it helps them reflect and reduce stress. Even a few lines each evening can be useful over time."),
    ("Any suggestions for a weekend day trip?", "A nearby nature park, a small town with a market or a museum you have not visited are all good options for a relaxed day."),
    ("How do I remove a coffee stain from a shirt?", "Rinse it with cold water from the back, apply a little liquid detergent, let it sit and then wash as usual."),
    ("What is a healthy snack for the afternoon?", "Nuts, yoghurt with fruit, hummus with vegetables or a boiled egg are all filling and easy to prepare."),
    ("How can I be more productive in meetings?", "Share an agenda in advance, keep a clear owner for each action and end with a short summary of decisions."),
    ("Can you explain what a firmware update is?", "Firmware is the low-level software inside a device. An update fixes bugs, improves security and sometimes adds features."),
    ("How do I choose a good backpack?", "Look for padded straps, a chest strap for heavy loads, a laptop sleeve if you need one and a size that fits your back."),
    ("What helps with dry skin in winter?", "Use a gentle cleanser, apply moisturiser right after washing, keep showers short and consider a humidifier at home."),
    ("Any tips for learning to cook?", "Start with a few simple recipes you enjoy, learn basic knife skills and taste as you go. Repetition builds confidence quickly."),
    ("How do I set up a simple budget?", "List your regular income and expenses, set aside savings first and track spending for a month to see where adjustments help."),
    ("What is a good stretch after sitting all day?", "A standing hip flexor stretch and a gentle forward fold help counter long hours of sitting. Hold each for a few slow breaths."),
    ("How often should I clean my laptop keyboard?", "A quick wipe every week and a deeper clean with compressed air every month or two keeps it in good shape."),
    ("Can you suggest a good book genre for a long flight?", "A gripping mystery or a light adventure novel works well, since it holds attention without needing deep concentration."),
    ("How can I make my home office quieter?", "Rugs, curtains and a bookshelf on a shared wall absorb sound. A small fan or white noise can mask background chatter."),
    ("What is the easiest way to start meditating?", "Sit comfortably, focus on your breath for a few minutes and gently return your attention whenever it wanders. Start small and be consistent."),
    ("Do you have tips for keeping a car clean?", "Keep a small bin and some wipes in the car, shake out the mats regularly and avoid eating while driving."),
    ("How should I prepare for a job interview?", "Research the company, prepare a few stories about your experience and have questions ready for the interviewer."),
    ("What is a good way to keep track of tasks?", "A simple list with a clear next action for each item works well. Review it every morning and cross things off as you go."),
    ("How do I make a good cup of tea?", "Use freshly boiled water, steep for the time suggested for the tea type and remove the leaves so it does not turn bitter."),
    ("Any advice on choosing running shoes?", "Try them on later in the day, leave a little room at the toe and choose a pair that feels comfortable right away."),
    ("How can I spend less time on my phone?", "Turn off non-essential notifications, keep the phone out of the bedroom and set app limits for the ones you overuse."),
    ("What should I do if my internet is slow?", "Restart the router, move closer to it or use a cable, and check whether other devices are using a lot of bandwidth."),
    ("How do I keep bread fresh longer?", "Store it in a bread box or paper bag at room temperature, and freeze slices you will not eat within a couple of days."),
    ("What is a fun activity for a rainy afternoon?", "Board games, baking something new, or starting a puzzle are all good ways to spend a rainy afternoon indoors."),
    ("Is there a good way to learn to touch type?", "Practise a little every day with a typing tutor, keep your eyes on the screen and focus on accuracy before speed."),
    ("How do I keep my plants free of pests?", "Inspect leaves regularly, wipe them with mild soapy water when you see pests and avoid overwatering, which attracts gnats."),
    ("What is a good warm up before exercise?", "A few minutes of light cardio followed by dynamic moves like leg swings and arm circles prepares the body well."),
    ("Any tips for writing a clear report?", "Start with the main conclusion, use short sections with headings and support each point with evidence or examples."),
    ("How should I prepare for a long drive?", "Check tyres and fluids, plan breaks every couple of hours, bring water and snacks and download music or podcasts in advance."),
    ("What is the best way to wash a wool sweater?", "Hand wash it in cool water with a gentle wool detergent, press out the water without wringing and dry it flat."),
    ("How do I make my emails sound friendlier?", "Open with a short greeting, use the reader's name, keep sentences simple and close with a warm sign-off."),
    ("How do I pick a good umbrella?", "Look for a sturdy frame with flexible ribs that bend instead of breaking in the wind, a comfortable handle and a canopy big enough to cover your bag as well. A vented canopy also helps on gusty days, and a compact model is easier to carry around every day."),
    ("What is a good routine for cleaning the kitchen?", "Wipe the counters and the stove after cooking, run the dishwasher every evening and empty the bin before it overflows. Once a week, clean the sink, the microwave and the fridge shelves so nothing builds up over time."),
    ("Can you give me tips for taking better photos with my phone?", "Clean the lens first, use natural light whenever you can, tap to focus on your subject and hold the phone steady. Try different angles, and turn on the grid lines to help keep the horizon straight and the composition balanced."),
    ("How do I stay motivated when learning something new?", "Set small goals you can reach each week, track your progress so you can see how far you have come, and connect the skill to something you care about. Learning with a friend or a group also keeps you accountable."),
    ("What should I keep in a basic first aid kit?", "Plasters in several sizes, sterile gauze, medical tape, antiseptic wipes, a pair of scissors, tweezers and some pain relief tablets are a good start. Check the kit every few months and replace anything that has expired."),
    ("How can I make a small apartment feel bigger?", "Use light colours on the walls, add a large mirror to reflect light, choose furniture with visible legs and keep surfaces clear. Storage that goes up the walls frees floor space and makes the room feel more open."),
    ("Any advice for keeping a conversation going with new people?", "Ask open questions, listen carefully and follow up on what they say rather than planning your next line. Sharing a little about yourself in return keeps the exchange balanced and comfortable for both sides."),
    ("How do I keep my shoes in good condition?", "Rotate between pairs so each one can dry out, clean off dirt soon after wearing them and use shoe trees for leather pairs. A waterproofing spray helps before the wet season starts."),
    ("What are good habits for healthy eyes when using screens?", "Follow the rule of looking at something far away every so often, keep the screen at arm's length, adjust the brightness to the room and blink often. Good lighting in the room also reduces strain."),
    ("How should I plan a picnic?", "Choose food that travels well, like sandwiches, fruit and salads in sealed containers, and pack a blanket, napkins and a bag for rubbish. Check the weather in the morning and bring something to sit on that does not mind damp grass."),
    ("What is the best way to declutter a wardrobe?", "Take everything out, keep only what fits and what you have worn recently, and donate the rest. Group the remaining clothes by type and colour so it is easy to see what you own and what you actually need."),
    ("How can I improve my handwriting?", "Slow down, hold the pen loosely and practise basic letter shapes for a few minutes each day. Lined paper helps keep letters a consistent size, and copying a short passage regularly builds a steady rhythm."),
    ("Any tips for working in a noisy cafe?", "Bring noise-cancelling headphones, pick a seat away from the counter and the door, and choose tasks that need less deep focus. Having a clear list of what you want to finish keeps you on track."),
    ("How do I keep my bike in good shape?", "Keep the tyres pumped to the right pressure, clean and oil the chain regularly and check the brakes before every ride. Storing the bike indoors protects it from rust and keeps the parts working smoothly for longer."),
    ("What should I think about before adopting a pet?", "Consider how much time you have each day, the costs of food and vet visits, the space in your home and who will look after the animal when you travel. Meeting the pet a few times before deciding also helps."),
    ("How do I write a good thank you note?", "Mention the specific gift or favour, say how you used it or why it mattered to you, and close with a warm wish for the other person. A few sincere sentences are better than a long formal letter."),
]

# Single-token neutral padding words used to hit the exact target length.
PAD_SENTENCES = [
    "That sounds like a good plan.", "I will keep that in mind.", "Thanks for the helpful advice.",
    "That is really useful to know.", "Good to hear, thank you.", "I appreciate the suggestion.",
]
