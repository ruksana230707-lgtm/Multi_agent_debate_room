
import html
import random

import streamlit as st

from backend.user_service import get_user_interests
from database.db import SessionLocal
from frontend.components import chips


TOPIC_BANK = {
    "Artificial Intelligence": [
        "Should AI replace human teachers?",
        "Should AI-generated content be regulated?",
        "Can artificial intelligence make fair decisions?",
        "Will AI create more jobs than it replaces?",
        "Should AI be used in medical diagnosis?",
        "Can humans fully trust artificial intelligence?"
    ],

    "Technology": [
        "Is technology making people less social?",
        "Should children have unrestricted access to technology?",
        "Is technology improving education?",
        "Should robots replace humans in dangerous jobs?",
        "Is digital privacy a basic human right?",
        "Can technology solve global problems?"
    ],

    "Education": [
        "Should college education be free?",
        "Are examinations the best way to evaluate students?",
        "Should practical learning replace traditional lectures?",
        "Should financial education be compulsory?",
        "Is online education as effective as classroom learning?",
        "Should school uniforms be compulsory?"
    ],

    "Science": [
        "Should space exploration receive more funding?",
        "Can scientific progress solve climate change?",
        "Should genetic engineering be regulated?",
        "Is nuclear energy a safe alternative?",
        "Should scientific research be publicly funded?",
        "Can science answer every question about life?"
    ],

    "Politics": [
        "Should voting be compulsory?",
        "Should young people have a greater role in politics?",
        "Should political education be compulsory?",
        "Is social media influencing democracy?",
        "Should election campaigns have stricter regulations?",
        "Should governments prioritise public healthcare?"
    ],

    "Environment": [
        "Should single-use plastic be completely banned?",
        "Should renewable energy replace fossil fuels?",
        "Should environmental education be compulsory?",
        "Should governments impose stricter pollution laws?",
        "Is individual action enough to protect the environment?",
        "Should deforestation carry stricter penalties?"
    ],

    "Business": [
        "Is entrepreneurship better than traditional employment?",
        "Should companies allow permanent work from home?",
        "Should businesses prioritise profit or social responsibility?",
        "Is online shopping harming local businesses?",
        "Should internships be compulsory for students?",
        "Can small businesses compete with large corporations?"
    ],

    "Health": [
        "Should mental health education be compulsory?",
        "Should healthcare be free for everyone?",
        "Is preventive healthcare more important than treatment?",
        "Should schools teach nutrition and health?",
        "Should governments regulate unhealthy food advertising?",
        "Is technology improving healthcare accessibility?"
    ],

    "Sports": [
        "Should sports be compulsory in schools?",
        "Should esports be recognised as traditional sports?",
        "Is teamwork more important than individual talent?",
        "Should athletes receive more government support?",
        "Should professional sports prioritise entertainment or competition?",
        "Can sports improve students' academic performance?"
    ],

    "Entertainment": [
        "Are movies influencing society positively?",
        "Should streaming platforms regulate their content?",
        "Are reality shows promoting unrealistic expectations?",
        "Is cinema more influential than social media?",
        "Should celebrities be responsible for their public influence?",
        "Are video games a valuable form of entertainment?"
    ],

    "Social Media": [
        "Should social media platforms have stricter regulations?",
        "Is online activism effective?",
        "Does social media increase social awareness?",
        "Should digital privacy be treated as a basic right?",
        "Is social media affecting student concentration?",
        "Should social media have age restrictions?"
    ],

    "Social Issues": [
        "Should community service be compulsory for students?",
        "Can education reduce social inequality?",
        "Should equal opportunities be guaranteed to everyone?",
        "Is online activism effective?",
        "Should digital privacy be a basic right?",
        "Can education create social change?"
    ],

    "History": [
        "Should history be taught through practical experiences?",
        "Can historical events shape modern politics?",
        "Should historical monuments receive more funding?",
        "Is preserving cultural heritage everyone's responsibility?",
        "Should history textbooks include multiple perspectives?",
        "Can studying history help prevent future conflicts?"
    ]
}


def get_personalised_topics(interests):

    matching_topics = []

    for interest in interests or []:

        category = str(interest).strip()

        if category in TOPIC_BANK:
            matching_topics.extend(TOPIC_BANK[category])

    # Remove duplicates while preserving order.
    matching_topics = list(dict.fromkeys(matching_topics))

    # Shuffle so the same six topics are not always displayed.
    random.shuffle(matching_topics)

    if len(matching_topics) < 6:

        other_topics = []

        for topics in TOPIC_BANK.values():
            other_topics.extend(topics)

        other_topics = [
            topic for topic in other_topics
            if topic not in matching_topics
        ]

        random.shuffle(other_topics)
        matching_topics.extend(other_topics)

    return matching_topics[:6]


def show_dashboard():

    username = st.session_state.get("username", "User")
    user_id = st.session_state.get("user_id")

    # Welcome banner
    st.markdown(
        f"""
        <div class="dr-banner">
            <h2>Hello, {html.escape(username)}! 👋</h2>
            <p>Ready to debate today? Explore ideas, challenge opinions
            and sharpen your debating skills.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Main dashboard actions
    st.markdown("### Quick Actions")

    col1, col2 = st.columns(2, gap="small")

    with col1:
        with st.container(border=True, height=230):

            st.markdown("### :material/forum: Start a Debate")

            st.write(
                "Choose a topic and explore different perspectives "
                "with AI debate agents."
            )

            if st.button(
                "Start New Debate",
                key="dashboard_start",
                use_container_width=True,
                type="primary"
            ):
                st.session_state["selected_topic"] = ""
                st.session_state["page"] = "start_debate"
                st.rerun()

    with col2:
        with st.container(border=True, height=230):

            st.markdown("### :material/history: Debate History")

            st.write(
                "Review your previous debates, scores "
                "and final verdicts."
            )

            if st.button(
                "View Debate History",
                key="dashboard_history",
                use_container_width=True
            ):
                st.session_state["page"] = "history"
                st.rerun()

    st.divider()

    # Interests
    st.markdown("### Your Interests")

    db = SessionLocal()

    try:
        interests = get_user_interests(db, user_id)
    except Exception as error:
        st.error(f"Unable to load interests: {error}")
        interests = []
    finally:
        db.close()

    interests = interests or []

    if interests:
        chips(interests)
    else:
        st.info("Choose your interests to get relevant topic suggestions.")

    if st.button(
        ":material/tune: Change Interests",
        key="dashboard_interests"
    ):
        st.session_state["page"] = "interests"
        st.rerun()

    st.divider()

    # Personalised suggested topics
    st.markdown("### Suggested Debate Topics")

    st.caption("Six topics selected based on your interests.")

    suggested_topics = get_personalised_topics(interests)

    topic_columns = st.columns(3, gap="small")

    for index, topic in enumerate(suggested_topics):

        with topic_columns[index % 3]:

            with st.container(border=True):

                st.markdown(
                    f'<div class="dr-topic">{html.escape(topic)}</div>',
                    unsafe_allow_html=True
                )

                if st.button(
                    "Debate This Topic",
                    key=f"dashboard_topic_{index}",
                    use_container_width=True
                ):
                    st.session_state["selected_topic"] = topic
                    st.session_state["debate_topic_input"] = topic
                    st.session_state["page"] = "start_debate"
                    st.rerun()
