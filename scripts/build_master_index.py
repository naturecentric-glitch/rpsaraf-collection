#!/usr/bin/env python3
"""
Build a comprehensive hierarchical index of R.P. Saraf Collected Works.

Outputs:
  index/master-index.json      — Hierarchical by volume with all metadata & summaries
  index/topic-index.json       — Articles grouped by topic categories
  index/chronological-index.json — Articles grouped by time period
  index/article-summaries.json — Executive summaries of all articles

Purpose: Enable RAG-based applications with fewer API calls by providing
a rich metadata layer for identifying relevant articles before full-text retrieval.
"""

import json
import os
import re
from pathlib import Path
from datetime import datetime
from collections import defaultdict

BASE = Path("/home/pawan/Documents/rpsaraf-collection")
RESTRUCTURED = BASE / "restructured"
INDEX_DIR = BASE / "index"

# ────────────────────────────────────────────────────────────────────
# TOPIC TAXONOMY
# Each topic has keywords matched against title + first paragraph.
# An article can belong to multiple topics.
# ────────────────────────────────────────────────────────────────────

TOPIC_TAXONOMY = {
    "jammu-kashmir": {
        "label": "Jammu & Kashmir",
        "description": "The Jammu-Kashmir conflict, peace process, elections, autonomy proposals, India-Pakistan dimension, and trilateral resolution framework",
        "keywords": [
            r"\bjammu", r"\bkashmir", r"\bj[\-\s]?k\b", r"\bhurriyat", r"\baphc\b",
            r"\btrilateral\b.*\bresol", r"\bkashmir\s+problem",
            r"\bcherar.*sharief", r"\bsrinagar", r"\bloc\b.*control",
            r"\bkashmir\s+struggle", r"\bkashmir\s+peace",
            r"\bkashmir\s+solution", r"\bkashmir\s+assembly",
        ],
    },
    "indian-political-economy": {
        "label": "Indian Political Economy",
        "description": "India's economic policy, budgets, planning, fiscal analysis, industrial policy, and economic crisis",
        "keywords": [
            r"\bbudget\b", r"\bfiscal\b", r"\beconomic\s+crisis",
            r"\bplanning\b.*\bindia", r"\bindustrial\s+policy",
            r"\bprice[s]?\b.*\brise", r"\binflation\b",
            r"\beconomic\s+reform", r"\bgdp\b", r"\bimf\b.*\bloan",
            r"\beconom(?:y|ic)\b.*\bindia", r"\bnational\s+gains",
            r"\bcrisis[\-\s]+ridden\s+econom",
        ],
    },
    "agriculture": {
        "label": "Agriculture & Farming",
        "description": "Agricultural crisis in India, farmer issues, Green Revolution, Punjab farming, land reform, rural development",
        "keywords": [
            r"\bagricult", r"\bfarmer", r"\bfarming\b", r"\bkisan\b",
            r"\bkheti\b", r"\bgreen\s+revolution", r"\bdryland\b",
            r"\bland\s+reform", r"\brural\s+develop",
            r"\bsuicide.*farmer", r"\bfarmer.*suicide",
            r"\bforest\b.*\bdweller", r"\bcrops?\b",
        ],
    },
    "labour-workers": {
        "label": "Labour & Workers' Movement",
        "description": "Workers' struggles, trade unionism, wages, surplus value, labour rights, unemployment, working class organization",
        "keywords": [
            r"\bworker[s']?\b", r"\bworking\s+class", r"\btrade\s+union",
            r"\blabour\b", r"\bwage[s]?\b", r"\bsurplus\s+value",
            r"\bunemploy", r"\bstrike\b", r"\bbonus\b",
            r"\bproletariat\b.*\bbarricade", r"\bclass\s+struggle",
            r"\blabour[\-\s]+capital\s+partner",
        ],
    },
    "us-imperialism": {
        "label": "US Imperialism & Superpowerism",
        "description": "Analysis and critique of US imperialism, foreign policy, military interventionism, economic domination, and Cold War strategy",
        "keywords": [
            r"\bus\s+imperial", r"\bamerican\s+imperial",
            r"\bus\s+superpower", r"\breagan", r"\bcia\b",
            r"\bpentagon\b", r"\bnato\b",
            r"\bus\s+imperialism", r"\breaganom",
            r"\bus\s+monopoly", r"\bwall\s+street",
            r"\bsuper[\-\s]*powerism", r"\bcolin\s+powell",
        ],
    },
    "soviet-russian-imperialism": {
        "label": "Soviet/Russian Social Imperialism",
        "description": "Analysis of Soviet Union as social-imperialist power, Russian economy, KGB, Brezhnev policies, CPSU degeneration, and post-Soviet Russia",
        "keywords": [
            r"\brussian\s+social\s+imperial", r"\bsoviet\b",
            r"\bkgb\b", r"\bbrezhnev\b", r"\bcpsu\b",
            r"\bkremlin\b", r"\brussian\s+econom",
            r"\bsocial\s+imperial(?!.*china)", r"\bcomecon\b",
            r"\brussia.{0,20}loot", r"\brussia.{0,20}savage",
        ],
    },
    "china": {
        "label": "China & Chinese Politics",
        "description": "Analysis of China's political trajectory, Mao Tse-tung Thought, Teng/Deng revisionism, CPC policy, Sino-Soviet relations, Chinese social imperialism",
        "keywords": [
            r"\bchina\b", r"\bchinese\b", r"\bmao\b", r"\bteng\b",
            r"\bdeng\b", r"\bcpc\b", r"\bbeijing\b", r"\bhua\s+kuo",
            r"\bchinese\s+revisionism", r"\bchinese\s+social\s+imperial",
            r"\bsino[\-\s]", r"\bthree\s+worlds?\s+theory",
            r"\bgang\s+of\s+four",
        ],
    },
    "indo-pak-relations": {
        "label": "India-Pakistan Relations",
        "description": "Indo-Pak relations, peace process, SAARC cooperation, nuclear rivalry, Kargil, summits",
        "keywords": [
            r"\bindo[\-\s]*pak", r"\bindia.*pakistan", r"\bpakistan.*india",
            r"\bsaarc\b", r"\bsouth\s+asia", r"\bkargil\b",
            r"\bagra\s+summit", r"\bn[\-\s]*weapon",
            r"\bnuclear.*india.*pak", r"\bpakistan.*future.*india",
            r"\bindia.*future.*pakistan",
        ],
    },
    "communist-movement-india": {
        "label": "Indian Communist Movement",
        "description": "CPI, CPM, CPI(ML) factions, Naxalbari movement, inter-party debates, revolutionary unity, line struggles in Indian communist movement",
        "keywords": [
            r"\bcpi\b", r"\bcpm\b", r"\bcpi[\(\s]*ml", r"\bnaxal",
            r"\bpulla\s+reddy", r"\bvinod\s+misra", r"\buccri\b",
            r"\bbhojpur\b", r"\bseetharamiah", r"\b(?:sn|sns)\s+clique",
            r"\brevisioni(?:st|sm)\b.*\bindia",
            r"\bpeoples?\s+war\s+group", r"\bpeoples?\s+voice\b",
            r"\bcentral\s+team\s+\(?ct\)?", r"\bthree\s+worldist",
            r"\breorganisation\s+committee", r"\bproletarian\s+line\b",
            r"\bmass\s+line\b", r"\bbolshevik\s+leninist",
            r"\bcommunist\s+league", r"\btrotskyist|trotskyite",
            r"\bghadar\s+party", r"\bapl\b.*congress",
            r"\brenegade\b.*\bclique", r"\bcomprador[\-\s]+revisionist",
        ],
    },
    "party-organization": {
        "label": "Party Organization & Documents",
        "description": "Party constitution, programme, congress proceedings, organizational principles, democratic centralism, party-building strategy",
        "keywords": [
            r"\bparty\s+constitution", r"\bparty\s+programme",
            r"\bcongress\s+of\s+the\b.*\bparty",
            r"\bdemocratic\s+centralism", r"\bparty\s+(?:life|building|education)",
            r"\bdraft\s+programme", r"\bdraft\s+rules",
            r"\bparty\s+name", r"\borganisat(?:ion|ional)\s+principle",
            r"\bfirst\s+congress\b.*\bproletari",
            r"\bsecond\s+congress\b",
            r"\btactical\s+line\b", r"\bgeneral\s+line\b.*revolution",
            r"\bgeneral\s+programme\b.*revolution",
        ],
    },
    "marxism-leninism-theory": {
        "label": "Marxism-Leninism & Revolutionary Theory",
        "description": "Marxist-Leninist theory, dialectical materialism, political economy, imperialism theory, revolution theory, class analysis",
        "keywords": [
            r"\bmarxis[mt]\b", r"\bleninis[mt]\b",
            r"\bmarx(?:ist)?[\-\s]+leninist?\b",
            r"\bdialecti(?:cs?|cal)\b", r"\bmaterialis[mt]\b",
            r"\bpolitical\s+econom", r"\bsurplus\s+value",
            r"\bimperialism\b.*\btheory", r"\btheory\s+of\s+imperialism",
            r"\bproletarian\s+revolution\b",
            r"\bepoch\s+of\s+imperialism", r"\bclass\s+(?:analysis|contradiction)",
            r"\bcapitalism\b.*\btransition", r"\bfeudalism\b.*\btransition",
            r"\bcommodity\s+production", r"\bcapitalist\s+profit",
            r"\bscientific\s+dialectics", r"\bphilosophy\b",
            r"\bmetaphysics\b", r"\bcontradiction\b.*\bfundamental",
            r"\bknowledge\b.*\bquestion", r"\bmotive\s+force",
            r"\btruth\b.*\bnature.*society", r"\blogic\b.*\buniversal",
            r"\bconcrete\s+investigation",
        ],
    },
    "nature-human-centric": {
        "label": "Nature-Human Centric Viewpoint",
        "description": "R.P. Saraf's Nature-Human Centric philosophy, NHC peoples movement, alternative to both capitalism and communism, pro-nature pro-human agenda",
        "keywords": [
            r"\bnature[\-\s]+human\s+centric", r"\bnhc[v]?\b",
            r"\bpro[\-\s]*nature\b.*\bpro[\-\s]*human",
            r"\bhuman\s+centric\b.*\bagenda",
            r"\bsustain(?:able|ed)\s+develop",
            r"\bsurvival\s+or\s+extinction",
            r"\breform\s+or\s+(?:get\s+)?perish",
        ],
    },
    "environment-climate": {
        "label": "Environment & Climate",
        "description": "Environmental crisis, climate change, global warming, ecology, pollution, Bali/Kyoto/Earth Summits, sustainable development",
        "keywords": [
            r"\benvironment", r"\bclimate\s+change", r"\bglobal\s+warming",
            r"\becolog", r"\bpollution\b", r"\bcarbon\b",
            r"\bearth\s+summit", r"\bbali\b.*\bsummit", r"\bkyoto\b",
            r"\beco[\-\s]*bio\s+crisis", r"\bplanet\b.*\bthreat",
            r"\bnature\s+and\s+man",
        ],
    },
    "world-affairs": {
        "label": "World Affairs & Geopolitics",
        "description": "International events, wars, treaties, Middle East, Europe, Africa, Latin America, non-aligned movement, UN affairs",
        "keywords": [
            r"\bworld\s+(?:war|crisis|capitalist|imperialist)",
            r"\bmiddle\s+east", r"\bisrael\b", r"\bpalestine\b",
            r"\biran\b", r"\biraq\b", r"\bsaddam\b",
            r"\bpoland\b", r"\balbani", r"\byugosla",
            r"\bvietnam", r"\bcambodia\b", r"\bkorea\b",
            r"\bafrica\b", r"\bzimbabwe\b", r"\blibya\b",
            r"\bel\s+salvador\b", r"\bcuba\b",
            r"\bira\s+hunger", r"\bbritish\s+imperial",
            r"\bnon[\-\s]*aligned", r"\bun\b.*\bsummit",
            r"\bsalt\s+ii", r"\begypt[\-\s]*israel",
            r"\bzionism\b", r"\bcommonwealth\b",
        ],
    },
    "indian-democracy-politics": {
        "label": "Indian Democracy & Domestic Politics",
        "description": "Indian elections, parliamentary system critique, state politics, BJP, Congress, Janata Party, coalition politics, political crisis",
        "keywords": [
            r"\belection[s]?\b.*\bindia", r"\bindia.*election",
            r"\bparliament(?:ary)?\b.*\bdemocracy",
            r"\bbjp\b", r"\bcongress\s+party", r"\bjanata\s+party",
            r"\bnda\b", r"\bupa\b", r"\bindira\b(?!.*clique.*imperial)",
            r"\bvajpayee\b", r"\bpoll\b.*\bverdict",
            r"\bassembly\s+election", r"\blok\s+sabha",
            r"\bboycott\b.*\belection",
            r"\bgovernment(?:al)?\s+crisis",
            r"\bpolitical\s+crisis", r"\bcoalition",
            r"\bfederal(?:ism)?\b",
        ],
    },
    "social-issues": {
        "label": "Social Issues",
        "description": "Caste oppression, minorities, gender equality, child labour, bonded labour, human rights, corruption, population, education",
        "keywords": [
            r"\bcaste\b", r"\bharijan", r"\bdalit\b",
            r"\bminority|minorities", r"\bmuslim\b.*\bcommunity",
            r"\bgender\s+equal", r"\bwoman[\-\s]*man",
            r"\bchild\s+labour", r"\bbonded\s+labour",
            r"\bhuman\s+rights\b", r"\bcorruption\b",
            r"\bpopulation\b.*\bgrowth", r"\bsc[s]?\s+.*\bst[s]?\b",
            r"\breservation[s]?\b", r"\bayodhya\b",
            r"\bhindutva\b", r"\bcommunal", r"\bmandir[\-\s]*masjid",
            r"\bconversion[s]?\b.*\breligio",
        ],
    },
    "punjab": {
        "label": "Punjab",
        "description": "Punjab politics, agriculture, Akali Dal, Khalistan, Punjab elections, power sector, state-specific issues",
        "keywords": [
            r"\bpunjab\b", r"\bakali\b", r"\bkhalistan\b",
            r"\bbarnala\b", r"\bchandigarh\b",
        ],
    },
    "northeast-india": {
        "label": "Northeast India",
        "description": "Northeast India's struggles, Assam movement, Tripura, Manipur, national oppression, insurgency",
        "keywords": [
            r"\bnorth[\-\s]*east(?:ern)?\b", r"\bassam\b",
            r"\btripura\b", r"\bmanipur\b", r"\bnagaland\b",
            r"\bnorth\s+east\b.*\brebell",
        ],
    },
    "terrorism-security": {
        "label": "Terrorism & Security",
        "description": "Terrorism analysis, state terrorism, national security, fascist laws, police killings, military solutions critique",
        "keywords": [
            r"\bterroris[mt]\b", r"\bnational\s+security",
            r"\bfascist\s+law", r"\bpolice\s+killing",
            r"\bmilitary\s+solution", r"\b9[\-/]11\b",
            r"\bsuperpower.*terrorism",
        ],
    },
    "indian-society-analysis": {
        "label": "Indian Society Analysis",
        "description": "Character of Indian society, semi-colonial semi-feudal analysis, comprador capitalism, feudalism, class structure, principal contradiction",
        "keywords": [
            r"\bindian\s+society\b", r"\bsemi[\-\s]*colonial",
            r"\bsemi[\-\s]*feudal", r"\bcomprador\b",
            r"\bfeudalism\b(?!.*transition)", r"\bimperialism\b.*\bloot",
            r"\bimperialism\b.*\bsuck", r"\bcompradorism\b",
            r"\bprincipal\s+(?:class\s+)?contradiction",
            r"\bnew\s+democratic\b", r"\bpeoples?\s+democratic\s+revolution",
            r"\bindian\s+classes\b", r"\bpresent\s+indian\s+society",
        ],
    },
    "energy-infrastructure": {
        "label": "Energy & Infrastructure",
        "description": "Electric power, telecom, water, infrastructure development, energy policy",
        "keywords": [
            r"\belectric\s+power", r"\benergy\b.*\bsource",
            r"\btelecom\b", r"\bwater\b.*\bapproach",
            r"\binfrastructure\b", r"\bpower\s+sector",
        ],
    },
}

# ────────────────────────────────────────────────────────────────────
# VOLUME METADATA (period, publication context)
# ────────────────────────────────────────────────────────────────────

VOLUME_INFO = {
    1: {
        "period": "2000–2010",
        "publication": "Internationalist Democratic Viewpoint / Nature-Human Centric Viewpoint",
        "description": "Later writings covering Nature-Human Centric philosophy, Jammu-Kashmir peace proposals, environment, agriculture, SAARC, world social forums, and critique of corporate capitalism. Represents R.P. Saraf's final philosophical evolution.",
        "phase": "Nature-Human Centric Phase",
    },
    2: {
        "period": "1998–2000",
        "publication": "Internationalist Democratic Viewpoint",
        "description": "Critique of Marxism, Gandhism, Hindutva, and caste politics. Analysis of Indian elections, budgets, Kargil conflict, Indo-Pak relations, nuclear weapons, and the turn-of-millennium challenges.",
        "phase": "Internationalist Democratic Phase",
    },
    3: {
        "period": "1994–1998",
        "publication": "Internationalist Democratic Viewpoint / IDP documents",
        "description": "India-Pakistan cooperation, minorities, human rights, Punjab, Kashmir elections, IDP party politics, South Asian affairs, agriculture, and the transition to internationalist democratic politics.",
        "phase": "Internationalist Democratic Phase",
    },
    4: {
        "period": "1991–1994",
        "publication": "Internationalist Democratic Viewpoint",
        "description": "Post-Soviet analysis, Indian budgets, Kashmir, Punjab elections, Earth Summit, sustained development, emerging global reality, federalism, and the ideological transformation from Marxism to democratic humanism.",
        "phase": "Post-Soviet Transition Phase",
    },
    5: {
        "period": "1988–1990",
        "publication": "Proletarian Viewpoint / transition period",
        "description": "Theoretical reassessment of India's social reality, critique of Soviet model, historical analysis of post-1947 India, and early transition from Marxist-Leninist to democratic humanist framework.",
        "phase": "Transition Phase",
    },
    6: {
        "period": "June 1986 – September 1987",
        "publication": "Proletarian Viewpoint",
        "description": "Last phase of Proletarian Viewpoint journal. Covers transition to Internationalist Democratic Viewpoint, Second Congress of IDP, critique of Gorbachev's glasnost/perestroika, Indian political and economic crisis.",
        "phase": "Late Proletarian Phase",
    },
    7: {
        "period": "March 1984 – December 1985",
        "publication": "Proletarian Viewpoint",
        "description": "Nuclear war danger, Indira Gandhi's assassination, Bhopal gas tragedy, Punjab crisis, Sikh genocide, superpower contention, and critique of various communist groups in India.",
        "phase": "Proletarian Phase",
    },
    8: {
        "period": "March 1983 – December 1983",
        "publication": "Proletarian Viewpoint / Revolutionary Viewpoint",
        "description": "Transition from Revolutionary Viewpoint to Proletarian Viewpoint. First Congress of Proletari Party, party programme debates, international situation analysis, critique of revisionism.",
        "phase": "Proletarian Phase",
    },
    9: {
        "period": "March 1981 – December 1982",
        "publication": "A Revolutionary Viewpoint",
        "description": "Revolutionary unity, international communist movement debates, Falklands War, Lebanon crisis, Polish crisis, party building, critique of Three Worldism, and economic analysis of imperialism.",
        "phase": "Revolutionary Phase",
    },
    10: {
        "period": "March 1979 – December 1980",
        "publication": "A Revolutionary Viewpoint",
        "description": "Party building articles, critique of revisionist groups, analysis of Soviet-US contention, Chinese revisionism, Indian political crisis, and theoretical works on imperialism and proletarian revolution.",
        "phase": "Revolutionary Phase",
    },
    11: {
        "period": "March 1978 – December 1978",
        "publication": "A Revolutionary Viewpoint (founding year)",
        "description": "Founding of A Revolutionary Viewpoint journal. General line and programme drafts, party constitution, analysis of Janata Party rule, critique of Chinese revisionism, Three Worlds Theory, and Albanian deviationism.",
        "phase": "Revolutionary Phase",
    },
    12: {
        "period": "Unknown",
        "publication": "Unknown",
        "description": "Volume 12 — content not yet restructured.",
        "phase": "Unknown",
    },
    13: {
        "period": "1975–1978 (estimated)",
        "publication": "Theoretical books / monographs",
        "description": "Six theoretical books: Scientific Dialectics (philosophy), Present Indian Society (class analysis), Why Revolution Not Yet Achieved, Situation of People's Democratic Revolution, Nature of Indian Classes, and a Hindi work on Indian state character.",
        "phase": "Revolutionary Phase (Theoretical Works)",
    },
}

# ────────────────────────────────────────────────────────────────────
# DATE EXTRACTION
# ────────────────────────────────────────────────────────────────────

MONTH_MAP = {
    "january": 1, "february": 2, "march": 3, "april": 4,
    "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12,
}

# Plausible publication year ranges per volume (for content-extracted dates)
VOLUME_DATE_RANGE = {
    1: (2000, 2010),
    2: (1997, 2002),
    3: (1994, 1998),
    4: (1991, 1994),
    5: (1987, 1991),
    13: (1970, 1980),
}


def extract_date_from_text(text, max_chars=2000, vol_num=None):
    """Extract the publication date from article text (first N chars).
    Uses volume-specific date range to filter out historical references."""
    # First check very beginning of text (first 500 chars) for date-like patterns
    # near headers like "Published:", "Written:", or standalone dates
    header_snippet = text[:500]
    year_range = VOLUME_DATE_RANGE.get(vol_num)

    # Look for explicit publication markers first
    pub_match = re.search(
        r'(?:Published|Written|Dated?)[:\s]+.*?(January|February|March|April|May|June|July|August|September|October|November|December)\s+((?:19|20)\d{2})',
        header_snippet, re.IGNORECASE
    )
    if pub_match:
        month_str, year_str = pub_match.group(1), pub_match.group(2)
        year = int(year_str)
        if not year_range or (year_range[0] <= year <= year_range[1]):
            return f"{month_str} {year_str}"

    snippet = text[:max_chars]
    # Pattern: Month Year (e.g., "December 2002", "March 1979")
    matches = re.findall(
        r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+((?:19|20)\d{2})\b',
        snippet, re.IGNORECASE
    )

    if matches and year_range:
        # Filter to plausible publication dates for this volume
        for month_str, year_str in matches:
            year = int(year_str)
            if year_range[0] <= year <= year_range[1]:
                return f"{month_str} {year_str}"
        # If no match in range, don't return a misleading date
        return ""
    elif matches:
        month_str, year_str = matches[0]
        return f"{month_str} {year_str}"

    # Pattern: just a year (only if constrained to plausible range)
    if year_range:
        years = re.findall(r'\b((?:19|20)\d{2})\b', header_snippet)
        for y in years:
            if year_range[0] <= int(y) <= year_range[1]:
                return y
    elif not year_range:
        years = re.findall(r'\b((?:19|20)\d{2})\b', header_snippet)
        if years:
            return years[0]
    return ""


def parse_date_sort_key(date_str):
    """Convert date string to sortable tuple (year, month)."""
    if not date_str:
        return (9999, 0)
    m = re.match(
        r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})',
        date_str, re.IGNORECASE
    )
    if m:
        month = MONTH_MAP.get(m.group(1).lower(), 0)
        year = int(m.group(2))
        return (year, month)
    m2 = re.match(r'(\d{4})', date_str)
    if m2:
        return (int(m2.group(1)), 0)
    return (9999, 0)


# ────────────────────────────────────────────────────────────────────
# SUMMARY EXTRACTION
# ────────────────────────────────────────────────────────────────────

def extract_summary(text, max_words=200):
    """Extract an executive summary from article text.
    Takes the first meaningful paragraph(s) up to max_words.
    Strips markdown headers and separators."""
    lines = text.split('\n')
    paragraphs = []
    current = []

    for line in lines:
        stripped = line.strip()
        # Skip markdown headers, separators, empty lines
        if stripped.startswith('#') or stripped == '---' or stripped == '':
            if current:
                paragraphs.append(' '.join(current))
                current = []
            continue
        current.append(stripped)

    if current:
        paragraphs.append(' '.join(current))

    # Build summary from paragraphs
    summary_words = []
    for para in paragraphs:
        words = para.split()
        if not words:
            continue
        # Skip very short lines (likely titles or labels)
        if len(words) < 5 and not summary_words:
            continue
        summary_words.extend(words)
        if len(summary_words) >= max_words:
            break

    summary = ' '.join(summary_words[:max_words])
    if len(summary_words) > max_words:
        # Try to end at a sentence boundary
        last_period = summary.rfind('.')
        last_question = summary.rfind('?')
        last_excl = summary.rfind('!')
        cut = max(last_period, last_question, last_excl)
        if cut > len(summary) * 0.5:
            summary = summary[:cut + 1]
        else:
            summary = summary + "..."

    return summary


def extract_key_themes(title, text, max_chars=3000):
    """Extract 3-6 key theme phrases from title and opening text."""
    snippet = (title + " " + text[:max_chars]).lower()
    themes = set()

    # Pattern-based theme extraction
    theme_patterns = [
        (r'\b(?:jammu[\-\s]*kashmir|j[\-\s]?k)\s+(?:problem|conflict|solution|peace)', "Jammu-Kashmir conflict"),
        (r'\bindo[\-\s]*pak\b', "Indo-Pak relations"),
        (r'\bnuclear\s+(?:weapon|war|test|disarm)', "Nuclear weapons"),
        (r'\bagricult(?:ure|ural)\s+crisis', "Agricultural crisis"),
        (r'\bunemploy(?:ment|ed)', "Unemployment"),
        (r'\bpoverty\b|poor\b.*\brich\b', "Poverty & inequality"),
        (r'\bclimate\s+change|global\s+warming', "Climate change"),
        (r'\benvironment(?:al)?\s+(?:crisis|threat|degradation)', "Environmental crisis"),
        (r'\bhuman\s+rights\b', "Human rights"),
        (r'\bgender\s+equal', "Gender equality"),
        (r'\bcaste\b|harijan|dalit', "Caste oppression"),
        (r'\bminorities\b', "Minorities"),
        (r'\bparliamentary\s+(?:democracy|election)', "Parliamentary democracy"),
        (r'\bus\s+imperial(?:ism|ist)', "US imperialism"),
        (r'\brussian\s+social\s+imperial', "Russian social imperialism"),
        (r'\bchinese\s+revisionism', "Chinese revisionism"),
        (r'\bthree\s+worlds?\s+theory', "Three Worlds Theory"),
        (r'\bmarxis[mt][\-\s]+leninis[mt]', "Marxism-Leninism"),
        (r'\bdialecti(?:cs?|cal)\s+materialis', "Dialectical materialism"),
        (r'\bproletarian\s+revolution', "Proletarian revolution"),
        (r'\bparty\s+(?:building|constitution|programme)', "Party building"),
        (r'\bdemocratic\s+centralism', "Democratic centralism"),
        (r'\btrade\s+union', "Trade unionism"),
        (r'\bworking\s+class', "Working class"),
        (r'\bfeudalisms?\b', "Feudalism"),
        (r'\bimperialism\b.*\bsuck|loot|blood', "Imperialist exploitation"),
        (r'\bcompradorism\b', "Comprador capitalism"),
        (r'\bpunjab\b', "Punjab"),
        (r'\bnorth[\-\s]*east(?:ern)?\s+india', "Northeast India"),
        (r'\bsaarc\b', "SAARC"),
        (r'\bworld\s+social\s+forum', "World Social Forum"),
        (r'\bnature[\-\s]+human\s+centric', "Nature-Human Centric"),
        (r'\bnaxal(?:bari|ite)', "Naxalbari movement"),
        (r'\bcpi[\(\s]*ml\)?', "CPI(ML)"),
        (r'\bcpm\b|cpim\b', "CPM"),
        (r'\bcpi\b(?!\s*[\(\s]*ml)', "CPI"),
        (r'\bterroris[mt]\b', "Terrorism"),
        (r'\bpopulation\b.*\bgrowth', "Population growth"),
        (r'\belectric\s+power|energy\s+(?:sector|crisis)', "Energy"),
    ]

    for pattern, theme in theme_patterns:
        if re.search(pattern, snippet, re.IGNORECASE):
            themes.add(theme)

    return sorted(themes)[:8]


# ────────────────────────────────────────────────────────────────────
# TOPIC CLASSIFICATION
# ────────────────────────────────────────────────────────────────────

def classify_article(title, text_snippet):
    """Classify article into topic categories. Returns list of topic IDs."""
    combined = (title + " " + text_snippet).lower()
    topics = []
    for topic_id, topic_def in TOPIC_TAXONOMY.items():
        for kw in topic_def["keywords"]:
            if re.search(kw, combined, re.IGNORECASE):
                topics.append(topic_id)
                break
    return topics


# ────────────────────────────────────────────────────────────────────
# MAIN
# ────────────────────────────────────────────────────────────────────

def main():
    print("=" * 70)
    print("BUILDING COMPREHENSIVE INDEX OF R.P. SARAF COLLECTED WORKS")
    print("=" * 70)

    INDEX_DIR.mkdir(parents=True, exist_ok=True)

    # ── Phase 1: Collect all article data ──────────────────────────
    print("\n[Phase 1] Collecting article data from all volumes...\n")

    all_articles = []
    volume_entries = []

    for vol_num in range(1, 14):
        vol_id = f"vol-{vol_num:02d}"
        meta_path = RESTRUCTURED / vol_id / "metadata.json"
        if not meta_path.exists():
            print(f"  {vol_id}: SKIPPED (no metadata)")
            continue

        with open(meta_path) as f:
            meta = json.load(f)

        chapters = meta.get("chapters", [])
        vol_info = VOLUME_INFO.get(vol_num, {})
        chapters_dir = RESTRUCTURED / vol_id / "chapters"

        vol_articles = []
        vol_total_words = 0

        for ch in chapters:
            title = ch["title"]
            wc = ch.get("word_count", 0)

            # Skip very small placeholder chapters
            if wc < 50:
                continue

            # Read article text
            ch_path = chapters_dir / ch["filename"]
            text = ""
            if ch_path.exists():
                text = ch_path.read_text(encoding="utf-8")

            # Get date
            date = ch.get("date", "")
            if not date and title.lower() != "foreword":
                date = extract_date_from_text(text, vol_num=vol_num)

            # Extract summary
            summary = extract_summary(text) if text else ""

            # Classify topics
            text_snippet = text[:3000] if text else ""
            topics = classify_article(title, text_snippet)

            # Extract key themes
            key_themes = extract_key_themes(title, text)

            # Build article ID
            article_id = f"v{vol_num:02d}-c{ch['chapter_number']:03d}"

            article_entry = {
                "id": article_id,
                "volume": vol_num,
                "chapter": ch["chapter_number"],
                "title": title,
                "filename": ch["filename"],
                "word_count": wc,
                "date": date,
                "topics": topics,
                "key_themes": key_themes,
                "summary": summary,
            }

            vol_articles.append(article_entry)
            all_articles.append(article_entry)
            vol_total_words += wc

        # Volume entry
        vol_entry = {
            "volume_number": vol_num,
            "volume_id": vol_id,
            "period": vol_info.get("period", "Unknown"),
            "phase": vol_info.get("phase", "Unknown"),
            "publication": vol_info.get("publication", "Unknown"),
            "description": vol_info.get("description", ""),
            "total_articles": len(vol_articles),
            "total_words": vol_total_words,
            "articles": vol_articles,
        }
        volume_entries.append(vol_entry)
        print(f"  {vol_id}: {len(vol_articles)} articles, {vol_total_words:,} words")

    print(f"\n  TOTAL: {len(all_articles)} articles across {len(volume_entries)} volumes")

    # ── Phase 2: Build hierarchical master index ────────────────────
    print("\n[Phase 2] Building master hierarchical index...")

    master_index = {
        "title": "R.P. Saraf Collected Works — Master Index",
        "author": "Ram Piara Saraf (1924–2012)",
        "description": "Comprehensive hierarchical index of all articles with metadata, topic classification, and executive summaries. Designed for RAG-based retrieval.",
        "generated": datetime.now().isoformat(),
        "statistics": {
            "total_volumes": len(volume_entries),
            "total_articles": len(all_articles),
            "total_words": sum(a["word_count"] for a in all_articles),
            "date_range": "1978–2010",
            "articles_with_dates": sum(1 for a in all_articles if a["date"]),
            "articles_without_dates": sum(1 for a in all_articles if not a["date"]),
        },
        "phases": [
            {"phase": "Revolutionary Phase", "period": "1975–1982", "volumes": [13, 11, 10, 9], "description": "Marxist-Leninist revolutionary period. Published 'A Revolutionary Viewpoint' journal. Focus on party-building, critique of revisionism, anti-imperialist analysis."},
            {"phase": "Proletarian Phase", "period": "1983–1987", "volumes": [8, 7, 6], "description": "Published 'Proletarian Viewpoint' journal. Proletari Party period. Analysis of nuclear danger, Indian crisis, and beginning of ideological reassessment."},
            {"phase": "Transition Phase", "period": "1988–1990", "volumes": [5], "description": "Reassessment of Marxist-Leninist framework in light of Soviet collapse. Theoretical rethinking of India's social reality."},
            {"phase": "Post-Soviet Transition Phase", "period": "1991–1994", "volumes": [4], "description": "Break from Marxism-Leninism. Formation of Internationalist Democratic Party. New approach to Kashmir, environment, sustainable development."},
            {"phase": "Internationalist Democratic Phase", "period": "1994–2000", "volumes": [3, 2], "description": "Internationalist Democratic Viewpoint period. Focus on India-Pakistan cooperation, human rights, democratic restructuring, federalism."},
            {"phase": "Nature-Human Centric Phase", "period": "2000–2010", "volumes": [1], "description": "Final philosophical evolution. Nature-Human Centric worldview replacing both capitalism and communism. Focus on environment, SAARC, agriculture, anti-superpowerism."},
        ],
        "topic_taxonomy": {k: {"label": v["label"], "description": v["description"]} for k, v in TOPIC_TAXONOMY.items()},
        "volumes": volume_entries,
    }

    master_path = INDEX_DIR / "master-index.json"
    with open(master_path, 'w', encoding='utf-8') as f:
        json.dump(master_index, f, indent=2, ensure_ascii=False)
    print(f"  Written: {master_path} ({master_path.stat().st_size // 1024}KB)")

    # ── Phase 3: Build topic index ──────────────────────────────────
    print("\n[Phase 3] Building topic index...")

    topic_index = {
        "title": "R.P. Saraf Collected Works — Topic Index",
        "description": "Articles grouped by topic for targeted retrieval. Each article may appear under multiple topics.",
        "generated": datetime.now().isoformat(),
        "topics": {},
    }

    for topic_id, topic_def in TOPIC_TAXONOMY.items():
        matching = [
            {
                "id": a["id"],
                "volume": a["volume"],
                "title": a["title"],
                "date": a["date"],
                "word_count": a["word_count"],
                "filename": a["filename"],
            }
            for a in all_articles if topic_id in a["topics"]
        ]
        topic_index["topics"][topic_id] = {
            "label": topic_def["label"],
            "description": topic_def["description"],
            "article_count": len(matching),
            "articles": matching,
        }
        print(f"  {topic_def['label']}: {len(matching)} articles")

    # Also count uncategorized
    uncategorized = [a for a in all_articles if not a["topics"]]
    if uncategorized:
        topic_index["topics"]["uncategorized"] = {
            "label": "Uncategorized",
            "description": "Articles not matching any topic category — may need manual review",
            "article_count": len(uncategorized),
            "articles": [
                {"id": a["id"], "volume": a["volume"], "title": a["title"],
                 "date": a["date"], "word_count": a["word_count"], "filename": a["filename"]}
                for a in uncategorized
            ],
        }
        print(f"  Uncategorized: {len(uncategorized)} articles")

    topic_path = INDEX_DIR / "topic-index.json"
    with open(topic_path, 'w', encoding='utf-8') as f:
        json.dump(topic_index, f, indent=2, ensure_ascii=False)
    print(f"  Written: {topic_path} ({topic_path.stat().st_size // 1024}KB)")

    # ── Phase 4: Build chronological index ──────────────────────────
    print("\n[Phase 4] Building chronological index...")

    # Group by year
    year_groups = defaultdict(list)
    undated = []
    for a in all_articles:
        sort_key = parse_date_sort_key(a["date"])
        if sort_key[0] == 9999:
            undated.append(a)
        else:
            year = sort_key[0]
            year_groups[year].append({
                "id": a["id"],
                "volume": a["volume"],
                "title": a["title"],
                "date": a["date"],
                "word_count": a["word_count"],
                "topics": a["topics"],
                "filename": a["filename"],
            })

    # Build decade groups too
    decade_groups = defaultdict(list)
    for year, articles in sorted(year_groups.items()):
        decade = f"{(year // 10) * 10}s"
        decade_groups[decade].extend(articles)

    chrono_index = {
        "title": "R.P. Saraf Collected Works — Chronological Index",
        "description": "Articles organized by publication date. Covers 1978–2010.",
        "generated": datetime.now().isoformat(),
        "by_decade": {},
        "by_year": {},
        "undated": {
            "count": len(undated),
            "note": "Articles where publication date could not be extracted from content",
            "articles": [
                {"id": a["id"], "volume": a["volume"], "title": a["title"],
                 "word_count": a["word_count"], "filename": a["filename"]}
                for a in undated
            ],
        }
    }

    for decade in sorted(decade_groups.keys()):
        chrono_index["by_decade"][decade] = {
            "article_count": len(decade_groups[decade]),
            "articles": decade_groups[decade],
        }

    for year in sorted(year_groups.keys()):
        chrono_index["by_year"][str(year)] = {
            "article_count": len(year_groups[year]),
            "articles": sorted(year_groups[year], key=lambda a: parse_date_sort_key(a["date"])),
        }

    chrono_path = INDEX_DIR / "chronological-index.json"
    with open(chrono_path, 'w', encoding='utf-8') as f:
        json.dump(chrono_index, f, indent=2, ensure_ascii=False)
    print(f"  Written: {chrono_path} ({chrono_path.stat().st_size // 1024}KB)")

    # ── Phase 5: Build article summaries index ──────────────────────
    print("\n[Phase 5] Building article summaries index...")

    summaries_index = {
        "title": "R.P. Saraf Collected Works — Article Summaries",
        "description": "Executive summaries (~200 words) of all articles for quick reference and RAG pre-filtering.",
        "generated": datetime.now().isoformat(),
        "total_articles": len(all_articles),
        "articles": {},
    }

    for a in all_articles:
        summaries_index["articles"][a["id"]] = {
            "title": a["title"],
            "volume": a["volume"],
            "date": a["date"],
            "word_count": a["word_count"],
            "topics": a["topics"],
            "key_themes": a["key_themes"],
            "summary": a["summary"],
            "path": f"restructured/vol-{a['volume']:02d}/chapters/{a['filename']}",
        }

    summaries_path = INDEX_DIR / "article-summaries.json"
    with open(summaries_path, 'w', encoding='utf-8') as f:
        json.dump(summaries_index, f, indent=2, ensure_ascii=False)
    print(f"  Written: {summaries_path} ({summaries_path.stat().st_size // 1024}KB)")

    # ── Phase 6: Generate RAG lookup helper ─────────────────────────
    print("\n[Phase 6] Building RAG lookup helper...")

    # A compact lookup table: article_id → {title, path, word_count, topics, date}
    # This is the minimal data needed to select articles for full-text retrieval
    lookup = {}
    for a in all_articles:
        lookup[a["id"]] = {
            "t": a["title"],
            "v": a["volume"],
            "p": f"restructured/vol-{a['volume']:02d}/chapters/{a['filename']}",
            "w": a["word_count"],
            "d": a["date"],
            "tp": a["topics"],
            "th": a["key_themes"],
        }

    lookup_index = {
        "description": "Compact article lookup for RAG systems. Keys: t=title, v=volume, p=path, w=word_count, d=date, tp=topics, th=themes",
        "generated": datetime.now().isoformat(),
        "count": len(lookup),
        "articles": lookup,
    }

    lookup_path = INDEX_DIR / "rag-lookup.json"
    with open(lookup_path, 'w', encoding='utf-8') as f:
        json.dump(lookup_index, f, indent=2, ensure_ascii=False)
    print(f"  Written: {lookup_path} ({lookup_path.stat().st_size // 1024}KB)")

    # ── Summary ─────────────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("INDEX GENERATION COMPLETE")
    print("=" * 70)
    print(f"\n  Articles indexed:  {len(all_articles)}")
    print(f"  With dates:        {sum(1 for a in all_articles if a['date'])}")
    print(f"  With topics:       {sum(1 for a in all_articles if a['topics'])}")
    print(f"  Uncategorized:     {len(uncategorized)}")
    print(f"  Total words:       {sum(a['word_count'] for a in all_articles):,}")

    print(f"\n  Files generated:")
    for p in [master_path, topic_path, chrono_path, summaries_path, lookup_path]:
        print(f"    {p.relative_to(BASE)}  ({p.stat().st_size // 1024}KB)")

    # Topic distribution
    print(f"\n  Topic distribution (top topics):")
    topic_counts = [(tid, sum(1 for a in all_articles if tid in a["topics"]))
                    for tid in TOPIC_TAXONOMY]
    topic_counts.sort(key=lambda x: x[1], reverse=True)
    for tid, count in topic_counts[:15]:
        print(f"    {TOPIC_TAXONOMY[tid]['label']:40s} {count:4d} articles")


if __name__ == "__main__":
    main()
