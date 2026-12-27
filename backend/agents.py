#creating 4 agents - search,reader,writer and critcal
from langgraph.prebuilt import create_react_agent
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from tools import web_search,scrape_url

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env", override=True)

DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
GROQ_MODEL = os.getenv("GROQ_MODEL", "").strip() or DEFAULT_GROQ_MODEL

# Keep GPT-OSS reasoning out of the report and critic feedback.
model_options = (
    {"reasoning_format": "hidden", "reasoning_effort": "low"}
    if GROQ_MODEL in {"openai/gpt-oss-120b", "openai/gpt-oss-20b"}
    else {}
)

llm = ChatGroq(
    model=GROQ_MODEL,
    temperature=0,
    timeout=60,
    max_tokens=1000,
    groq_api_key=os.getenv("GROQ_API_KEY"),
    **model_options,
)

#creating agent--1st 
def build_search_agent():
    return create_react_agent(
        model=llm,
        tools=[web_search]
    )
#2nd agent
def build_reader_agent():
    return create_react_agent(
        model=llm,
        tools=[scrape_url]
    )

#creating 2 chains- writer and critic chain
#writer chain - using runnables/lce pipline

writer_prompt = ChatPromptTemplate.from_messages([ #a lists
("system", "You are an expert research writer. Write clear, structured and insightful reports. Use clean Markdown for formatting (e.g. ## headings, **bold text**, and bullet points)."),
    ("human", """Write a detailed research report on the topic below.

Topic: {topic}

Research Gathered:
{research}

Structure the report as:
- Introduction
- Key Findings (minimum 3 well-explained points)
- Conclusion
- Sources (list all URLs found in the research)

Be detailed, factual and professional. Please use standard Markdown formatting: use `##` for sections and sub-sections, `**` for bolding, and standard bullet points `-` (not mixed symbols) so it can be parsed correctly."""),
])

#invoking writer chain 
writer_chain = writer_prompt | llm.bind(max_tokens=1800) | StrOutputParser()

#critic_chain

critic_prompt= ChatPromptTemplate.from_messages([
     ("system", "You are a sharp and constructive research critic. Be honest and specific."),
    ("human", """Review the research report below and evaluate it strictly.

Report:
{report}

Respond in this exact format:

Score: X/10

Strengths:
- ...
- ...

Areas to Improve:
- ...
- ...

One line verdict:
..."""),
])

critic_chain= critic_prompt | llm | StrOutputParser()
