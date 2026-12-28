# Project Overview

## What PharmaTrack is

PharmaTrack is an end-to-end pharmaceutical inventory intelligence
prototype: a web application that monitors medicine stock across
warehouses, surfaces stockout and expiry risk before they become
losses, scores supplier reliability, and turns reorder policy into
concrete procurement recommendations — all read-only analytics over a
synthetic 2024–2025 dataset (219,300 daily inventory records, 7,612
purchase orders, 60 medicines, 5 warehouses, 8 suppliers).

## Who it is for

- **Pharmacy / hospital inventory managers** who need one calm view of
  availability, expiry exposure and inbound supply.
- **Procurement teams** deciding what to reorder, from whom, and how urgently.
- **Operations reviewers** auditing supplier performance and recurring
  stockout patterns.
- **Students and reviewers** evaluating a complete analytics-to-product
  build: data modelling, a tested calculations core, an API, and two
  frontends.

## Problems it addresses

Stockouts that block care; overstock that ties up working capital;
medicines expiring on shelves; supplier delays discovered too late;
demand variability handled by gut feel; and inventory data scattered
across spreadsheets with no audit trail from number → source row.

## Why it was built

The platform evolved from **PharmaTrack Analytics**, an earlier
pharmaceutical supply-chain analytics project, into a full product
prototype: the same verified calculations are now served by a FastAPI
backend over PostgreSQL and presented through a designed web console
(React) with a Streamlit fallback edition. Every headline figure is
traceable to an audited source value (snapshot ₹39,082,452.53 on
2025-12-31) and covered by tests.

## Honest scope

This is a prototype on **synthetic data**. It performs no dispensing,
ordering or payments, uses no machine learning, and is not validated
for clinical or operational use. See *Limitations* in the
[README](../README.md) and the [project report](PharmaTrack_Project_Report.pdf).
