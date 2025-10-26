"""
from googlesearch import search
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import os

# UPDATED: Modern LangChain imports
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field
from pathlib import Path

# --- Helper: fetch readable text from a list of urls (site-limited search) ---
def get_company_pages(company_name, max_results=5):
    query = f"{company_name} site:.za" 
    # we need to put company name and site link to get the result, since it is site limited research.
    try:
        urls = [u for u in search(query, num_results=max_results)]
    except Exception:
        urls = []
    pages = []
    for u in urls:
        try:
            r = requests.get(u, timeout=6, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code != 200:
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            text = ' '.join(p.get_text(separator=' ').strip() for p in soup.find_all('p'))
            pages.append((u, text))
        except Exception:
            # ignore transient errors per URL
            continue
    return pages

# --- Define extraction schema using Pydantic ---
class CompanyInfo(BaseModel):
    business_model: str = Field(description="Business model, e.g. BNPL, telco financing, bank-led, etc.")
    financing_types: str = Field(description="Types of financing offered, e.g., installment, lease-to-own, BNPL.")
    avg_interest_rate: str = Field(description="Interest rate in percentage if mentioned; otherwise leave empty.")
    headquarters_city: str = Field(description="Headquarters city if found.")

# Set up parser
parser = JsonOutputParser(pydantic_object=CompanyInfo)

# template = """
# You are a fact-extraction assistant. Given text from public web pages about a company,
# extract the requested fields. Output must be valid JSON matching the format instructions.

# Text to analyze:
# {text}

# {format_instructions}
"""

prompt = PromptTemplate(
    template=template,
    input_variables=["text"],
    partial_variables={"format_instructions": parser.get_format_instructions()},
)

# --- Initialize the LLM (updated import path) ---
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key="sk-abcdef1234567890abcdef1234567890abcdef12")


# --- Load CSV ---
csv_path = Path("S:\\Shreshth\\My applications\\New\\Full time\\Google Apprenticeships\\Data Analytics\\assignment_uno_southAfrica.csv")
df = pd.read_csv(csv_path)

print(df.shape)
print(df.columns)
print(df.head())

# Prepare lists to collect extracted values
business_models = []
financing_types_list = []
avg_interest_rates = []
headquarters_cities = []
source_urls_list = []
extraction_notes = []

# Loop over rows (you can limit with df.head(10) for testing)
for idx, row in df.iterrows():
    company_name = row.get("name") or row.get("legal_name") or ""
    if not company_name:
        # nothing to look up
        business_models.append(pd.NA)
        financing_types_list.append(pd.NA)
        avg_interest_rates.append(pd.NA)
        headquarters_cities.append(pd.NA)
        source_urls_list.append("")
        extraction_notes.append("no_company_name")
        continue

    # 1) Fetch pages
    pages = get_company_pages(company_name)
    urls = [u for u, _ in pages]
    source_urls_list.append(";".join(urls))

    # 2) Combine text (limit length to keep prompt cost reasonable)
    combined_text = " ".join(t for _, t in pages)
    # If nothing found, push empty values
    if not combined_text.strip():
        business_models.append(pd.NA)
        financing_types_list.append(pd.NA)
        avg_interest_rates.append(pd.NA)
        headquarters_cities.append(pd.NA)
        extraction_notes.append("no_pages_found")
        # polite delay
        time.sleep(1.2)
        continue

    # limit combined_text length (e.g., first 30k chars) to avoid token overload
    combined_text = combined_text[:30000]

    # 3) Call LLM with structured parser
    try:
        # Create the chain and invoke it
        chain = prompt | llm | parser
        parsed = chain.invoke({"text": combined_text})
    except Exception as e:
        # on error, store NA and a brief note
        business_models.append(pd.NA)
        financing_types_list.append(pd.NA)
        avg_interest_rates.append(pd.NA)
        headquarters_cities.append(pd.NA)
        extraction_notes.append(f"llm_error:{repr(e)[:120]}")
        time.sleep(1.5)
        continue

    # 4) Append parsed values (safe-get with defaults)
    business_models.append(parsed.get("business_model") or pd.NA)
    financing_types_list.append(parsed.get("financing_types") or pd.NA)
    avg_interest_rates.append(parsed.get("avg_interest_rate") or pd.NA)
    headquarters_cities.append(parsed.get("headquarters_city") or pd.NA)
    extraction_notes.append("ok")

    # polite delay between iterations
    time.sleep(1.0)

# --- assign lists back to dataframe ---
df["business_model"] = business_models
df["financing_types"] = financing_types_list
df["avg_interest_rate"] = avg_interest_rates
df["headquarters_city"] = headquarters_cities
df["source_urls"] = source_urls_list
df["extraction_note"] = extraction_notes

print(df.head())

# --- Save enriched CSV ---
out_path = r"S:\\Internship Assignments and Projects\\Sorvanis\\enriched_southAfrica.csv"
df.to_csv(out_path, index=False)
print("Saved enriched CSV to:", out_path)
"""

# from googlesearch import search
from duckduckgo_search import DDGS
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
from pathlib import Path

# --- Modern LangChain imports ---
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

# --- Helper: fetch readable text from URLs ---
def get_company_pages(company_name, max_results=5):
    # BROADEN QUERY – don't restrict to only .za
    query = f"{company_name} South Africa financing"
    try:
        urls = [u for u in DDGS(query, num_results=max_results)]
    except Exception:
        urls = []
    pages = []
    for u in urls:
        try:
            r = requests.get(u, timeout=6, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code != 200:
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            text = ' '.join(p.get_text(separator=' ').strip() for p in soup.find_all('p'))
            pages.append((u, text))
        except Exception as e:
            print(f"Error fetching {u}: {e}")
            continue
    return pages


# --- Define extraction schema using Pydantic ---
class CompanyInfo(BaseModel):
    business_model: str = Field(description="Business model, e.g. BNPL, telco financing, bank-led, etc.")
    financing_types: str = Field(description="Types of financing offered, e.g., installment, lease-to-own, BNPL.")
    avg_interest_rate: str = Field(description="Interest rate in percentage if mentioned; otherwise leave empty.")
    headquarters_city: str = Field(description="Headquarters city if found.")


# --- Initialize parser and LLM ---
parser = JsonOutputParser(pydantic_object=CompanyInfo)

template = """
You are a data extraction assistant. Given web text about a company, extract key information.

Text to analyze:
{text}

{format_instructions}
"""

prompt = PromptTemplate(
    template=template,
    input_variables=["text"],
    partial_variables={"format_instructions": parser.get_format_instructions()},
)

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key="sk-abcdef1234567890abcdef1234567890abcdef12")

# --- Load CSV ---
csv_path = Path("S:\\Shreshth\\My applications\\New\\Full time\\Google Apprenticeships\\Data Analytics\\assignment_uno_southAfrica.csv")  # use relative path for portability
df = pd.read_csv(csv_path)

# --- Lists to collect extracted data ---
business_models, financing_types_list, avg_interest_rates, headquarters_cities = [], [], [], []
source_urls_list, extraction_notes = [], []

# --- Iterate over companies ---
for idx, row in df.iterrows():
    company_name = row.get("name") or row.get("legal_name") or ""
    print(f"\n🔍 Processing {idx+1}/{len(df)}: {company_name}")

    if not company_name.strip():
        for lst in [business_models, financing_types_list, avg_interest_rates, headquarters_cities]:
            lst.append(pd.NA)
        source_urls_list.append("")
        extraction_notes.append("no_company_name")
        continue

    # --- Step 1: Scrape pages ---
    pages = get_company_pages(company_name)
    urls = [u for u, _ in pages]
    source_urls_list.append(";".join(urls))

    combined_text = " ".join(t for _, t in pages)
    if not combined_text.strip():
        for lst in [business_models, financing_types_list, avg_interest_rates, headquarters_cities]:
            lst.append(pd.NA)
        extraction_notes.append("no_pages_found")
        print("⚠️ No pages found.")
        time.sleep(3.5)
        continue

    combined_text = combined_text[:25000]  # keep prompt manageable

    # --- Step 2: LLM Extraction ---
    try:
        chain = prompt | llm | parser
        parsed = chain.invoke({"text": combined_text})

        # FIX: Parsed is a Pydantic object, convert to dict
        parsed_dict = parsed.dict() if hasattr(parsed, "dict") else parsed

        print("✅ Extracted:", parsed_dict)

        business_models.append(parsed_dict.get("business_model", pd.NA))
        financing_types_list.append(parsed_dict.get("financing_types", pd.NA))
        avg_interest_rates.append(parsed_dict.get("avg_interest_rate", pd.NA))
        headquarters_cities.append(parsed_dict.get("headquarters_city", pd.NA))
        extraction_notes.append("ok")

    except Exception as e:
        print(f"❌ LLM error: {e}")
        for lst in [business_models, financing_types_list, avg_interest_rates, headquarters_cities]:
            lst.append(pd.NA)
        extraction_notes.append(f"llm_error:{str(e)[:80]}")

    time.sleep(1.5)  # polite delay to avoid rate limits

# --- Step 3: Save enriched results ---
df["business_model"] = business_models
df["financing_types"] = financing_types_list
df["avg_interest_rate"] = avg_interest_rates
df["headquarters_city"] = headquarters_cities
df["source_urls"] = source_urls_list
df["extraction_note"] = extraction_notes

out_path = "enriched_southAfrica.csv"
df.to_csv(out_path, index=False)
print(f"\n✅ Saved enriched CSV to: {out_path}")
