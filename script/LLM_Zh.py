# Author: Yan Cong
# Date: December, 21, 2026

import os, re, json, math, pandas as pd, torch
from collections import Counter
from transformers import AutoTokenizer, AutoModelForCausalLM

df = pd.read_csv(jj + 'data.csv')

MODEL_NAME = "hfl/chinese-llama-2-7b"
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, use_fast=True)
model = AutoModelForCausalLM.from_pretrained(
    MODEL_NAME,
    device_map="auto",
    **bnb_config
)
model.eval()

N_SAMPLES = 10
MAX_NEW_TOKENS = 16
TEMPERATURE = 1.0

anchor_col = "llama2Chinese_utt_can"
insert_at = df.columns.get_loc(anchor_col) + 1 if anchor_col in df.columns else len(df.columns)

col_answer   = "llama2Chinese_utt_can_bin_answer"
col_conf     = "llama2Chinese_utt_can_bin_conf"
col_counts   = "llama2Chinese_utt_can_bin_counts"
col_mapping  = "llama2Chinese_utt_can_bin_mapping"

for offset, (cn, fill) in enumerate([
    (col_answer,  None),
    (col_conf,    None),
    (col_counts,  None),
    (col_mapping, None),
    (col_prompt,  None),
]):
    if cn not in df.columns:
        df.insert(insert_at + offset, cn, [None]*len(df))

for i, row in df.iterrows():

    if random.random() < 0.5:
        label_map = {"A": "可以", "B": "不能"}
    else:
        label_map = {"A": "不能", "B": "可以"}

    context   = str(row["context"])
    utterance = str(row["utterance"])

    prompt = build_prompt_binary(context, utterance, label_map)

    raw_samples = sample_predictions(
        prompt,
        n=N_SAMPLES,
        max_new_tokens=MAX_NEW_TOKENS,
        temperature=TEMPERATURE
    )
    extracted = [extract_choice_ab(s) for s in raw_samples]
    vote, conf, counts = majority_vote_ab(extracted)

    df.at[i, col_answer]  = vote
    df.at[i, col_conf]    = conf
    df.at[i, col_counts]  = json.dumps(counts, ensure_ascii=False)
    df.at[i, col_mapping] = f"A={label_map['A']},B={label_map['B']}"
    df.at[i, col_prompt]  = prompt

    df.to_csv(jj + 'data.csv', index=False, encoding="utf-8")

    semantic = None
    if vote in ("A","B"):
        semantic = label_map[vote]


N_SAMPLES = 10
MAX_NEW_TOKENS = 16
TEMPERATURE = 1.0

anchor_col = "llama2Chinese_no_qud_alt"
insert_at = df.columns.get_loc(anchor_col) + 1 if anchor_col in df.columns else len(df.columns)

df.insert(insert_at,     "llama2Chinese_no_qud_alt_answer", [None]*len(df))
df.insert(insert_at + 1, "llama2Chinese_no_qud_alt_conf",   [None]*len(df))
df.insert(insert_at + 2, "llama2Chinese_no_qud_alt_counts", [None]*len(df))

for i, row in df.iterrows():
    options = {
        "A": row["utterance"],
        "B": row["utterance_hen"],
        "C": row["utterance_bijiao"],
        "D": row["utterance_bijiao_neg_pos"],
        "E": row["utterance_hen_neg_comp"],
    }
    prompt = build_prompt(row["context"], options)

    raw_samples = sample_predictions(
        prompt,
        n=N_SAMPLES,
        max_new_tokens=MAX_NEW_TOKENS,
        temperature=TEMPERATURE
    )
    extracted = [extract_choice(s) for s in raw_samples]
    vote, conf, counts = majority_vote(extracted)

    df.at[i, "llama2Chinese_no_qud_alt_answer"] = vote
    df.at[i, "llama2Chinese_no_qud_alt_conf"]   = conf
    df.at[i, "llama2Chinese_no_qud_alt_counts"] = json.dumps(counts, ensure_ascii=False)

    df.to_csv(jj + 'data.csv', index=False, encoding="utf-8")
