import pandas as pd
from tqdm import tqdm
import os

from retriever import Retriever
from graph import build_graph
from logger import log
from utils import clean_text


def load_corpus():
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(BASE_DIR, "data")

    docs = []

    for domain in ["hackerrank", "claude", "visa"]:
        domain_path = os.path.join(data_dir, domain)

        for root, _, files in os.walk(domain_path):
            for file in files:
                if file.endswith(".txt") or file.endswith(".md"):
                    path = os.path.join(root, file)

                    try:
                        with open(path, "r", encoding="utf-8") as f:
                            content = f.read().strip()

                            # chunking
                            chunks = content.split("\n\n")
                            docs.extend([c.strip() for c in chunks if len(c.strip()) > 50])
                    except:
                        continue

    return docs


def main(input_file, output_file):

    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    input_path = os.path.join(BASE_DIR, "support_tickets", input_file)
    output_path = os.path.join(BASE_DIR, "support_tickets", output_file)

    df = pd.read_csv(input_path)
    # Normalize column names so both `Issue` and `issue` work.
    df.columns = [str(col).strip().lower() for col in df.columns]

    docs = load_corpus()
    retriever = Retriever(docs)

    graph = build_graph(retriever)

    outputs = []

    for _, row in tqdm(df.iterrows(), total=len(df)):
        issue = row.get("issue", "")
        subject = row.get("subject", "")
        company = row.get("company", "")

        issue = "" if pd.isna(issue) else str(issue)
        subject = "" if pd.isna(subject) else str(subject)
        company = "" if pd.isna(company) else str(company)

        ticket_text = clean_text(issue=issue, subject=subject)
        # Add company as a weak routing signal for the classifier.
        text = f"{company} {ticket_text}".strip()

        state = {"text": text}

        result = graph.invoke(state)

        log(f"\nINPUT: {text}")
        log(f"OUTPUT: {result}")

        outputs.append({
            "status": result["decision"],
            "product_area": result["product_area"],
            "response": result["response"],
            "justification": result["justification"],
            "request_type": result["request_type"]
        })

    pd.DataFrame(outputs).to_csv(output_path, index=False)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)

    args = parser.parse_args()

    main(args.input, args.output)