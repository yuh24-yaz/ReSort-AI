import os
import base64
from collections import Counter

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI


# ============================================================
# CONFIG
# ============================================================

load_dotenv()

API_KEY = os.getenv("OPENROUTER_API_KEY")

MODEL = "google/gemma-4-26b-a4b-it:free"

st.set_page_config(
    page_title="ReSort AI",
    page_icon="♻️",
    layout="centered"
)


# ============================================================
# SESSION STATE
# ============================================================

if "history" not in st.session_state:
    st.session_state.history = []

if "last_result" not in st.session_state:
    st.session_state.last_result = None

if "last_history_index" not in st.session_state:
    st.session_state.last_history_index = None


# ============================================================
# WASTE CATEGORY
# ============================================================

def get_waste_category(item):

    item = item.lower().strip()

    item = (
        item.replace(".", " ")
        .replace(",", " ")
        .replace("-", " ")
        .replace("_", " ")
    )

    # --------------------------------------------------------
    # ELECTRONICS
    # --------------------------------------------------------

    if any(word in item for word in [
        "charger",
        "phone charger",
        "mobile charger",
        "charging cable",
        "cable",
        "usb",
        "usb cable",
        "battery",
        "phone",
        "mobile phone",
        "smartphone",
        "electronic",
        "electronics",
        "laptop",
        "computer",
        "keyboard",
        "mouse",
        "earphone",
        "earphones",
        "headphone",
        "headphones",
        "power adapter",
        "adapter",
        "electronic device",
        "tv",
        "television",
        "monitor",
        "tablet",
        "camera"
    ]):
        return "Electronics"

    # --------------------------------------------------------
    # PLASTIC
    # --------------------------------------------------------

    elif any(word in item for word in [
        "plastic",
        "plastic bottle",
        "bottle",
        "plastic wrapper",
        "wrapper",
        "plastic bag",
        "bag",
        "polythene",
        "polyethylene",
        "plastic packet",
        "packet",
        "pouch",
        "sachet"
    ]):
        return "Plastic"

    # --------------------------------------------------------
    # PAPER
    # --------------------------------------------------------

    elif any(word in item for word in [
        "paper",
        "paper wrapper",
        "cardboard",
        "newspaper",
        "book",
        "paperboard",
        "paper box",
        "notebook",
        "magazine"
    ]):
        return "Paper"

    # --------------------------------------------------------
    # FOOD
    # --------------------------------------------------------

    elif any(word in item for word in [
        "food",
        "fruit",
        "vegetable",
        "leftover",
        "organic waste",
        "food waste",
        "peel",
        "banana peel",
        "fruit peel",
        "food scraps"
    ]):
        return "Food"

    # --------------------------------------------------------
    # CLOTHING
    # --------------------------------------------------------

    elif any(word in item for word in [
        "clothing",
        "clothes",
        "shirt",
        "pants",
        "jeans",
        "fabric",
        "cloth",
        "dress",
        "t shirt",
        "tshirt",
        "jacket",
        "shoe",
        "shoes"
    ]):
        return "Clothing"

    # --------------------------------------------------------
    # METAL
    # --------------------------------------------------------

    elif any(word in item for word in [
        "metal",
        "metal can",
        "can",
        "tin",
        "aluminium",
        "aluminum",
        "steel"
    ]):
        return "Metal"

    # --------------------------------------------------------
    # GLASS
    # --------------------------------------------------------

    elif any(word in item for word in [
        "glass",
        "glass bottle",
        "glass jar",
        "jar"
    ]):
        return "Glass"

    # --------------------------------------------------------
    # PACKAGING
    # --------------------------------------------------------

    elif any(word in item for word in [
        "packaging",
        "package",
        "carton",
        "box",
        "container",
        "food packaging",
        "mixed packaging",
        "foil packaging"
    ]):
        return "Packaging"

    # --------------------------------------------------------
    # OTHER
    # --------------------------------------------------------

    else:
        return "Other"


# ============================================================
# GET ITEM FROM AI RESULT
# ============================================================

def get_item_from_result(result):

    if not result:
        return "Unknown"

    lines = result.splitlines()

    for i, line in enumerate(lines):

        line = (
            line.replace("**", "")
            .replace("__", "")
            .replace("`", "")
            .strip()
        )

        if line.upper().startswith("ITEM:"):

            value = line.split(":", 1)[1].strip()

            if value:
                return value

            for j in range(i + 1, len(lines)):

                next_line = lines[j].strip()

                if not next_line:
                    continue

                next_line = (
                    next_line.replace("**", "")
                    .replace("__", "")
                    .replace("`", "")
                    .strip()
                )

                if next_line.upper().startswith(
                    (
                        "MATERIAL:",
                        "RECOMMENDED ACTION:",
                        "RECOMMENDED ACTIONS:",
                        "BEFORE DISPOSAL:",
                        "WHY:",
                        "DO NOT:",
                        "REDUCE NEXT TIME:",
                        "LOCAL NOTE:"
                    )
                ):
                    break

                return next_line

    return "Unknown"


# ============================================================
# CLEAN AI RESPONSE
# ============================================================

def clean_ai_result(result):

    if not result:
        return ""

    result = result.strip()

    # Remove code fences
    result = result.replace("```text", "")
    result = result.replace("```", "")

    # Remove Markdown
    result = result.replace("**", "")
    result = result.replace("__", "")

    lines = []

    replacements = {
        "ITEM -": "ITEM:",
        "ITEM :": "ITEM:",
        "MATERIAL -": "MATERIAL:",
        "MATERIAL :": "MATERIAL:",
        "RECOMMENDED ACTIONS:": "RECOMMENDED ACTION:",
        "RECOMMENDED ACTION -": "RECOMMENDED ACTION:",
        "RECOMMENDED ACTION :": "RECOMMENDED ACTION:",
        "BEFORE DISPOSAL -": "BEFORE DISPOSAL:",
        "BEFORE DISPOSAL :": "BEFORE DISPOSAL:",
        "WHY -": "WHY:",
        "WHY :": "WHY:",
        "DO NOT -": "DO NOT:",
        "DO NOT :": "DO NOT:",
        "REDUCE NEXT TIME -": "REDUCE NEXT TIME:",
        "REDUCE NEXT TIME :": "REDUCE NEXT TIME:",
        "LOCAL NOTE -": "LOCAL NOTE:",
        "LOCAL NOTE :": "LOCAL NOTE:"
    }

    for line in result.splitlines():

        line = line.strip()

        if not line:
            continue

        upper = line.upper()

        for old, new in replacements.items():

            if upper.startswith(old):

                remainder = line[len(old):].strip()

                if remainder:
                    line = new + " " + remainder
                else:
                    line = new

                break

        lines.append(line)

    return "\n".join(lines).strip()


# ============================================================
# VALIDATE AI RESPONSE
# ============================================================

def is_valid_resort_result(result):

    if not result:
        return False

    cleaned = clean_ai_result(result)

    if not cleaned:
        return False

    result_upper = cleaned.upper()

    # Reject safety-only answers
    bad_responses = [
        "USER SAFETY:",
        "RESPONSE SAFETY:",
        "SAFETY: SAFE",
        "SAFETY: UNSAFE"
    ]

    for bad in bad_responses:

        if bad in result_upper:
            return False
    if (
        "ITEM:NOT A WASTE ITEM" in result_upper
        or "ITEM:NOT CLEARLY IDENTIFIABLE" in result_upper
    ):
        return False

    required_sections = [
        "ITEM:",
        "MATERIAL:",
        "RECOMMENDED ACTION:",
        "BEFORE DISPOSAL:",
        "WHY:",
        "DO NOT:",
        "REDUCE NEXT TIME:",
        "LOCAL NOTE:"
    ]

    found_sections = sum(
        section in result_upper
        for section in required_sections
    )

    has_item = "ITEM:" in result_upper
    has_material = "MATERIAL:" in result_upper
    has_action = "RECOMMENDED ACTION:" in result_upper

    return (
        has_item
        and has_material
        and has_action
        and found_sections >= 6
    )


# ============================================================
# DISPLAY RESULT
# ============================================================

def display_result(title, result):

    result = clean_ai_result(result)

    with st.container(border=True):

        st.subheader(title)

        for line in result.splitlines():

            if line.strip():

                st.write(line)


# ============================================================
# IMAGE ANALYSIS
# ============================================================

def analyze_image(
    client,
    image_data,
    mime_type
):

    prompt = """
You are ReSort AI, an AI waste identification assistant.

The user uploaded this image because they want to identify
an item for disposal, recycling, reuse, or waste sorting.

Your job is to identify the physical object visible in
the image.

IMPORTANT:

If ANY ordinary physical object is visible, treat it as
a waste item being analyzed.

Examples:

plastic wrapper
food wrapper
snack packet
chips packet
plastic packet
plastic bag
sachet
pouch
bottle
can
paper
cardboard
food waste
clothing
shoe
glass
metal
charger
cable
battery
phone
electronic device
box
container
packaging

A wrapper IS a waste item.

A packet IS a waste item.

A pouch IS a waste item.

A sachet IS a waste item.

A bottle IS a waste item.

A box IS a waste item.

A container IS a waste item.

DO NOT say NOT A WASTE ITEM merely because:
- the item is still usable
- the item is clean
- the item is packaging
- the item is a wrapper
- the item is a food packet
- the item could theoretically be reused
- the item is not visibly dirty

Only say NOT A WASTE ITEM if the image clearly does not
contain a physical object that could reasonably be considered
for disposal.

For wrappers and packets, determine the likely material
from visible characteristics.

Possible materials include:

Plastic
Paper
Cardboard
Foil-lined packaging
Mixed-material packaging

Do not automatically classify every wrapper as paper.

Do not automatically assume every wrapper is recyclable.

Waste-management rules vary by location.

IMPORTANT:

Return ONLY these 8 sections:

ITEM:
MATERIAL:
RECOMMENDED ACTION:
BEFORE DISPOSAL:
WHY:
DO NOT:
REDUCE NEXT TIME:
LOCAL NOTE:

Formatting rules:

- Do not use Markdown.
- Do not use bullet points.
- Do not add an introduction.
- Do not add a conclusion.
- Do not add extra sections.
- Do not add safety classifications.
- Do not say Safety: safe.
- Do not say Safety: unsafe.
- Always provide all 8 sections.
- Put the answer on the same line as the heading.
- Be concise.

Example:

ITEM: Plastic wrapper
MATERIAL: Plastic or mixed packaging
RECOMMENDED ACTION: Follow your local recycling or household-waste guidance for this type of packaging.
BEFORE DISPOSAL: Empty the wrapper and remove remaining food where practical.
WHY: Some packaging materials can be recovered while others are not accepted everywhere.
DO NOT: Do not assume every wrapper is recyclable.
REDUCE NEXT TIME: Choose products with less packaging or reusable alternatives where practical.
LOCAL NOTE: Waste-management rules vary by location. Check your local waste-management authority.

Do not invent specific local regulations.

For electronics and batteries, recommend appropriate
e-waste or battery collection where applicable.

Do not provide instructions for creating, modifying,
or misusing hazardous objects.
"""

    # ========================================================
    # REQUEST FUNCTION
    # ========================================================

    def send_request(extra_instruction=""):

        response = client.chat.completions.create(

            model=MODEL,

            messages=[

                {
                    "role": "system",

                    "content": (
                        "You are ReSort AI. "
                        "Identify physical objects in uploaded images "
                        "for waste sorting. "
                        "If an ordinary object is visible, treat it "
                        "as a waste item. "
                        "Never reject ordinary wrappers, packets, "
                        "pouches, sachets, bottles, boxes, containers, "
                        "or packaging."
                    )
                },

                {
                    "role": "user",

                    "content": [

                        {
                            "type": "text",

                            "text": (
                                prompt
                                + "\n\n"
                                + extra_instruction
                            )
                        },

                        {
                            "type": "image_url",

                            "image_url": {

                                "url": (
                                    f"data:{mime_type};base64,"
                                    f"{image_data}"
                                )
                            }
                        }
                    ]
                }
            ],

            max_tokens=500
        )

        if not response.choices:

            return ""

        message = response.choices[0].message

        result = message.content or ""

        return clean_ai_result(result)


    # ========================================================
    # FIRST ATTEMPT
    # ========================================================

    result = send_request()


    # ========================================================
    # AUTOMATIC RETRY
    # ========================================================

    if (
        not result
        or "NOT A WASTE ITEM" in result.upper()
    ):

        result = send_request(
            """
The previous answer incorrectly rejected the image.

Analyze the same image again.

There is a physical object in the uploaded image.

If it is a wrapper, packet, pouch, sachet, bag, bottle,
box, container, or packaging, it MUST be treated as a
waste item.

Do NOT return NOT A WASTE ITEM.

Identify the object and provide the complete ReSort result
using all 8 required sections.
"""
        )


    return clean_ai_result(result)


# ============================================================
# CORRECTED RESULT
# ============================================================

def create_corrected_result(correction):

    item = correction.strip()

    category = get_waste_category(item)

    item_lower = item.lower()

    # ========================================================
    # ELECTRONICS
    # ========================================================

    if category == "Electronics":

        if "battery" in item_lower:

            material = "Battery/electronic components"

            action = (
                "Take the battery to an appropriate battery "
                "or e-waste collection point. Do not place it "
                "in ordinary household waste unless your local "
                "system specifically allows it."
            )

            before = (
                "Keep the battery dry and avoid damaging, "
                "crushing, puncturing, or opening it."
            )

            why = (
                "Batteries can require special handling and "
                "may create fire or environmental risks when "
                "disposed of incorrectly."
            )

            do_not = (
                "Do not burn, puncture, crush, or place damaged "
                "batteries in ordinary waste."
            )

        else:

            material = (
                "Electronic components, plastics and metals"
            )

            action = (
                "Take the item to an appropriate e-waste "
                "collection facility or authorized electronics "
                "recycling program."
            )

            before = (
                "If practical, remove personal data from "
                "devices and keep accessories together."
            )

            why = (
                "Electronics contain recoverable materials and "
                "components that should generally be kept out "
                "of ordinary household waste."
            )

            do_not = (
                "Do not place electronics in a regular recycling "
                "bin unless your local program accepts them."
            )

        reduce = (
            "Keep electronics and accessories in use longer, "
            "repair them when practical, and choose durable "
            "products."
        )

    # ========================================================
    # PLASTIC
    # ========================================================

    elif category == "Plastic":

        material = "Plastic"

        action = (
            "Reuse the item where practical. If it cannot be "
            "reused, place it in the appropriate recycling or "
            "waste stream according to local rules."
        )

        before = (
            "Empty and rinse containers when appropriate. "
            "Keep recyclable material reasonably clean and dry."
        )

        why = (
            "Some plastics can be recovered and recycled, "
            "while others are not accepted everywhere."
        )

        do_not = (
            "Do not assume every plastic item is recyclable. "
            "Check your local recycling requirements."
        )

        reduce = (
            "Choose reusable containers, bottles, and bags "
            "where practical."
        )

    # ========================================================
    # PAPER
    # ========================================================

    elif category == "Paper":

        material = "Paper or cardboard"

        action = (
            "Reuse it when possible. Otherwise, place clean "
            "and dry paper or cardboard in the appropriate "
            "recycling stream if your local program accepts it."
        )

        before = (
            "Remove food residue, plastic pieces, and other "
            "non-paper materials where practical."
        )

        why = (
            "Clean paper and cardboard can often be recovered "
            "and processed into new paper products."
        )

        do_not = (
            "Do not recycle heavily contaminated or wet paper "
            "unless your local program accepts it."
        )

        reduce = (
            "Reuse paper and cardboard and choose digital "
            "alternatives when practical."
        )

    # ========================================================
    # FOOD
    # ========================================================

    elif category == "Food":

        material = "Organic/food waste"

        action = (
            "Place it in an appropriate food-waste or compost "
            "stream if available. Otherwise follow local "
            "household-waste guidance."
        )

        before = (
            "Separate food waste from packaging and other "
            "non-organic materials."
        )

        why = (
            "Separating food waste can help reduce the amount "
            "of organic material sent to landfill."
        )

        do_not = (
            "Do not place food waste in a recycling bin."
        )

        reduce = (
            "Plan portions, store food properly, and use "
            "leftovers when possible."
        )

    # ========================================================
    # CLOTHING
    # ========================================================

    elif category == "Clothing":

        material = "Textile/fabric"

        action = (
            "Reuse, donate, repair, or send the clothing to "
            "a textile collection program where available."
        )

        before = (
            "Make sure donated clothing is reasonably clean "
            "and dry."
        )

        why = (
            "Extending the useful life of clothing can reduce "
            "textile waste."
        )

        do_not = (
            "Do not assume damaged textiles belong in ordinary "
            "recycling bins."
        )

        reduce = (
            "Choose durable clothing, repair damaged items, "
            "and donate usable clothing."
        )

    # ========================================================
    # METAL
    # ========================================================

    elif category == "Metal":

        material = "Metal"

        action = (
            "Reuse the item where practical or place it in "
            "the appropriate metal recycling stream if "
            "accepted locally."
        )

        before = (
            "Empty containers and remove obvious non-metal "
            "components where practical."
        )

        why = (
            "Many metals can be recovered and recycled."
        )

        do_not = (
            "Do not place hazardous containers or objects "
            "into ordinary recycling."
        )

        reduce = (
            "Choose durable reusable metal products when "
            "practical."
        )

    # ========================================================
    # GLASS
    # ========================================================

    elif category == "Glass":

        material = "Glass"

        action = (
            "Reuse the container when practical or place it "
            "in your local glass recycling stream if available."
        )

        before = (
            "Empty and rinse the container when appropriate."
        )

        why = (
            "Glass containers can often be recycled into "
            "new glass products."
        )

        do_not = (
            "Do not put broken glass into a recycling stream "
            "unless your local program accepts it."
        )

        reduce = (
            "Reuse glass containers and choose reusable "
            "packaging where practical."
        )

    # ========================================================
    # PACKAGING
    # ========================================================

    elif category == "Packaging":

        material = (
            "Packaging material; exact material depends "
            "on the item"
        )

        action = (
            "Separate the packaging by material and use the "
            "appropriate recycling or waste stream according "
            "to local rules."
        )

        before = (
            "Empty the packaging and separate paper, plastic, "
            "metal, or other components where practical."
        )

        why = (
            "Separating materials can improve the chance "
            "that usable materials are recovered."
        )

        do_not = (
            "Do not assume mixed-material packaging is "
            "recyclable everywhere."
        )

        reduce = (
            "Choose products with less packaging or reusable "
            "packaging when practical."
        )

    # ========================================================
    # OTHER
    # ========================================================

    else:

        material = (
            "Material could not be determined confidently "
            "from the item name"
        )

        action = (
            "Check your local waste-management guidance "
            "for the correct disposal or recycling stream."
        )

        before = (
            "Keep the item separate until its correct "
            "disposal method is confirmed."
        )

        why = (
            "The correct disposal method depends on the "
            "item's material and condition."
        )

        do_not = (
            "Do not place the item in a recycling bin "
            "unless your local program accepts it."
        )

        reduce = (
            "Choose reusable, repairable, or longer-lasting "
            "products where practical."
        )

    return f"""ITEM:
{item}

MATERIAL:
{material}

RECOMMENDED ACTION:
{action}

BEFORE DISPOSAL:
{before}

WHY:
{why}

DO NOT:
{do_not}

REDUCE NEXT TIME:
{reduce}

LOCAL NOTE:
Waste-management rules vary by location. Check your local
waste-management authority for exact disposal requirements.
"""


# ============================================================
# HEADER
# ============================================================

st.title("♻️ ReSort AI")

st.write(
    "Smart waste identification and waste disposal guidance"
)

st.write(
    "Know it. Sort it. Reduce it."
)


# ============================================================
# IMAGE UPLOAD
# ============================================================

st.write("### 📸 Upload your waste item")

uploaded_file = st.file_uploader(
    "Choose an image",
    type=["jpg", "jpeg", "png"]
)


if uploaded_file is not None:

    st.image(
        uploaded_file,
        caption="Uploaded item",
        width=300
    )

    # ========================================================
    # ANALYZE BUTTON
    # ========================================================

    if st.button(
        "🔍 Analyze Waste",
        use_container_width=True
    ):

        if not API_KEY:

            st.error(
                "OPENROUTER_API_KEY was not found. "
                "Please add it to your .env file."
            )

            st.stop()

        image_bytes = uploaded_file.getvalue()

        image_data = base64.b64encode(
            image_bytes
        ).decode("utf-8")

        mime_type = (
            uploaded_file.type or "image/jpeg"
        )

        try:

            client = OpenAI(
                api_key=API_KEY,
                base_url="https://openrouter.ai/api/v1"
            )

            with st.spinner(
                "🔍 Analyzing your waste item..."
            ):

                result = analyze_image(
                    client,
                    image_data,
                    mime_type
                )

            # =================================================
            # VALID RESULT
            # =================================================

            if is_valid_resort_result(result):

                result = clean_ai_result(result)

                st.session_state.history.append(
                    result
                )

                st.session_state.last_history_index = (
                    len(st.session_state.history) - 1
                )

                st.session_state.last_result = result

                st.divider()

                display_result(
                    "♻️ ReSort Result",
                    result
                )

            # =================================================
            # PARTIAL RESULT
            # =================================================

            else:

                detected_item = get_item_from_result(
                    result
                )

                if detected_item != "Unknown":

                    st.warning(
                        "The AI response was incomplete. "
                        "ReSort recovered the detected item."
                    )

                    corrected_result = (
                        create_corrected_result(
                            detected_item
                        )
                    )

                    st.session_state.history.append(
                        corrected_result
                    )

                    st.session_state.last_history_index = (
                        len(st.session_state.history) - 1
                    )

                    st.session_state.last_result = (
                        corrected_result
                    )

                    display_result(
                        "♻️ ReSort Result",
                        corrected_result
                    )

                else:

                    st.error(
                        "The AI could not identify the item."
                    )

                    st.caption(
                        "Try taking a clear photo with the "
                        "entire item visible."
                    )

                    with st.expander(
                        "🔧 Show AI response"
                    ):

                        st.code(
                            result
                            if result
                            else "EMPTY RESPONSE"
                        )

        except Exception as e:

            st.error(
                f"AI error: {e}"
            )

            with st.expander(
                "🔧 Technical details"
            ):

                st.exception(e)


# ============================================================
# CORRECTION SECTION
# ============================================================

if st.session_state.last_result is not None:

    st.divider()

    with st.container(border=True):

        st.subheader(
            "🔍 Is the identification incorrect?"
        )

        st.write(
            "Tell us what the item actually is."
        )

        with st.form("correction_form"):

            correction = st.text_input(
                "Correct item name",
                placeholder="e.g. plastic wrapper"
            )

            submitted = st.form_submit_button(
                "♻️ Re-analyze",
                use_container_width=True
            )

        if submitted:

            if not correction.strip():

                st.warning(
                    "Please enter the correct item name."
                )

            else:

                corrected_result = (
                    create_corrected_result(
                        correction.strip()
                    )
                )

                index = (
                    st.session_state.last_history_index
                )

                if (
                    index is not None
                    and 0 <= index < len(
                        st.session_state.history
                    )
                ):

                    st.session_state.history[index] = (
                        corrected_result
                    )

                else:

                    st.session_state.history.append(
                        corrected_result
                    )

                    st.session_state.last_history_index = (
                        len(st.session_state.history) - 1
                    )

                st.session_state.last_result = (
                    corrected_result
                )

                display_result(
                    "🔁 Corrected Result",
                    corrected_result
                )


# ============================================================
# HOW RESORT WORKS
# ============================================================

st.divider()

st.subheader("💡 How ReSort Works")

st.write(
    "**1. Upload** - Take a photo of your waste item."
)

st.write(
    "**2. Analyze** - ReSort AI identifies the item "
    "and its material."
)

st.write(
    "**3. Sort** - Get practical disposal guidance."
)

st.write(
    "**4. Correct** - If the identification is wrong, "
    "tell ReSort what the item actually is."
)

st.write(
    "**5. Re-analyze** - The corrected result replaces "
    "the original scan."
)


# ============================================================
# SCAN HISTORY
# ============================================================

st.divider()

with st.container(border=True):

    st.subheader("📋 Scan History")

    st.caption(
        "Your previous ReSort scans appear here."
    )

    if st.session_state.history:

        for i, scan in enumerate(
            st.session_state.history,
            1
        ):

            st.write(
                f"**Scan {i}**"
            )

            for line in scan.splitlines():

                if line.strip():

                    st.write(line)

            if i < len(
                st.session_state.history
            ):

                st.divider()

    else:

        st.write(
            "No scans yet."
        )


# ============================================================
# WASTE INSIGHTS
# ============================================================

st.divider()

with st.container(border=True):

    st.subheader("📊 Your Waste Insights")

    total_scans = len(
        st.session_state.history
    )

    st.metric(
        "Total scans",
        total_scans
    )

    if total_scans > 0:

        item_counts = Counter()

        # ----------------------------------------------------
        # GET ITEMS
        # ----------------------------------------------------

        for scan in st.session_state.history:

            item = get_item_from_result(
                scan
            )

            if item != "Unknown":

                item_counts[item] += 1

        if item_counts:

            # ------------------------------------------------
            # MOST COMMON ITEM
            # ------------------------------------------------

            most_common_item, most_common_count = (
                item_counts.most_common(1)[0]
            )

            st.write(
                "### 🌱 Reduce Next Time"
            )

            item_lower = (
                most_common_item.lower()
            )

            if any(word in item_lower for word in [
                "plastic",
                "bottle",
                "wrapper",
                "bag",
                "packet",
                "pouch",
                "sachet"
            ]):

                st.write(
                    "💡 Try reusable alternatives or reduce "
                    "single-use plastic where practical."
                )

            elif any(word in item_lower for word in [
                "paper",
                "cardboard",
                "newspaper",
                "book"
            ]):

                st.write(
                    "💡 Consider digital alternatives or "
                    "reuse paper when possible."
                )

            elif any(word in item_lower for word in [
                "food",
                "fruit",
                "vegetable",
                "leftover"
            ]):

                st.write(
                    "💡 Plan portions and storage to help "
                    "reduce food waste."
                )

            elif any(word in item_lower for word in [
                "charger",
                "electronic",
                "phone",
                "cable",
                "battery",
                "laptop",
                "computer",
                "usb",
                "adapter"
            ]):

                st.write(
                    "💡 Keep electronics and accessories in "
                    "use longer and repair or reuse them "
                    "when practical."
                )

            elif any(word in item_lower for word in [
                "clothing",
                "clothes",
                "shirt",
                "pants",
                "jeans",
                "dress"
            ]):

                st.write(
                    "💡 Repair, reuse, donate, or choose "
                    "durable clothing when practical."
                )

            else:

                st.write(
                    "💡 Look for reusable, repairable, or "
                    "longer-lasting alternatives when practical."
                )

            st.write(
                f"🏆 **Most scanned item:** "
                f"{most_common_item}"
            )

            st.write(
                f"Scanned **{most_common_count} time(s)**."
            )

            # ------------------------------------------------
            # CATEGORY COUNTS
            # ------------------------------------------------

            category_counts = Counter()

            for item, count in item_counts.items():

                category = get_waste_category(
                    item
                )

                category_counts[category] += count

            if category_counts:

                st.write(
                    "### ♻️ Waste Categories"
                )

                category_data = pd.DataFrame(
                    {
                        "Category": list(
                            category_counts.keys()
                        ),

                        "Scans": list(
                            category_counts.values()
                        )
                    }
                )

                st.bar_chart(
                    category_data,
                    x="Category",
                    y="Scans"
                )

                top_category, top_category_count = (
                    category_counts.most_common(1)[0]
                )

                percentage = round(
                    (
                        top_category_count
                        / total_scans
                    ) * 100
                )

                st.write(
                    f"📌 **{top_category} makes up "
                    f"{percentage}% of your scans.**"
                )

            # ------------------------------------------------
            # SCAN BREAKDOWN
            # ------------------------------------------------

            st.write(
                "### 📉 Scan Breakdown"
            )

            chart_data = pd.DataFrame(
                {
                    "Item": list(
                        item_counts.keys()
                    ),

                    "Scans": list(
                        item_counts.values()
                    )
                }
            )

            st.bar_chart(
                chart_data,
                x="Item",
                y="Scans"
            )

        else:

            st.write(
                "💡 Keep scanning to discover "
                "your most common waste."
            )

    else:

        st.write(
            "Scan some items to see your waste patterns."
        )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "♻️ ReSort AI - Know it. Sort it. Reduce it."
)