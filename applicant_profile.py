"""
Applicant profile for AI-assisted job matching (EE / NYC metro edition).
Edit this file to update Eric's background, preferences, and scoring guidance.
"""

# ── Core profile ──────────────────────────────────────────────────────────────
PROFILE = """
NAME: Eric Wenner

CURRENT: Quality Technician II, CTG - Crestwood Technology Group, Yonkers NY
(March 2025 – present). Early-career electrical & computer engineer.

EDUCATION:
- M.S. Electrical and Computer Engineering, University of Rochester (Aug 2024 – Dec 2024).
- B.S. Electrical and Computer Engineering, University of Rochester (2020 – 2024).

RESEARCH & PRIOR EXPERIENCE:
- 2D Nanoelectronics Researcher, University of Rochester (Jan 2022 – Dec 2024, 3 yrs):
  Characterized graphene thickness using optical microscopy and atomic force
  microscopy (AFM). Identified tri-layer graphene (~10μm × 3μm) on silicon
  substrate. Wu Lab (labsites.rochester.edu/swulab/).
- Quality Engineer intern, Echelon Supply and Service (Summer 2024): Built and
  implemented testing plans; industry-standards compliance.
- R&D Co-op, Baxter International (Summer 2022): Ran and debugged a
  temperature/humidity chamber. Modeled device functionality in MathWorks
  System Composer.

CORE STRENGTHS (spans three tracks — cast wide, let jobs sort themselves):
1. Semiconductor / device R&D — 2D materials characterization, thin-film /
   nanoelectronic device physics, cleanroom-adjacent lab skills, optical
   microscopy, AFM.
2. Quality / test / validation engineering — test plan development,
   industry-standards compliance, environmental testing (temp/humidity),
   quality auditing.
3. General R&D and systems modeling — MathWorks / MATLAB / Simulink,
   System Composer, debugging instrumentation, cross-functional co-op work.

LOCATION: Lyndhurst, NJ (Bergen County). Prefers NYC metro area:
Manhattan, north/central NJ, Yonkers/Westchester, western Long Island,
lower Fairfield County CT.

TARGET LEVEL: Engineer I / Associate Engineer / New Grad rotational program /
early-career QE, test engineer, or R&D scientist roles. NOT seeking:
senior / staff / principal / manager-level roles (10+ yrs experience required).

OTHER: Clarinetist (Symphoria Young Artists Orchestra, NY All State Orchestra).
"""

# ── Search terms for APIs ─────────────────────────────────────────────────────
# Cast wide across all three tracks; the relevance filter + Claude scoring
# handle the noise downstream.
SEARCH_TERMS = [
    # General EE
    "electrical engineer",
    "electrical engineer entry level",
    "engineer I electrical",
    "associate electrical engineer",
    # Semiconductor / device R&D
    "semiconductor engineer",
    "device engineer",
    "process engineer semiconductor",
    "nanoelectronics",
    "thin film engineer",
    # Test / QE / validation
    "test engineer",
    "hardware test engineer",
    "validation engineer",
    "quality engineer",
    "quality assurance engineer",
    # R&D / systems
    "hardware engineer",
    "electronics engineer",
    "research engineer",
    "R&D engineer",
]

# ── Blocklist: filter BEFORE Claude to save API cost ─────────────────────────
# Jobs containing ANY of these phrases (case-insensitive) are dropped entirely.
# Be careful with common words like "senior" — they'd nuke descriptions that
# just mention working with senior engineers. Prefer specific title/level tokens.
BLOCKLIST_KW = [
    # Too senior for early-career
    "10+ years", "10 years of", "12+ years", "15+ years", "15 years of",
    "principal engineer", "staff engineer", "director of engineering",
    "engineering director", "vp of engineering", "vice president of",
    "senior manager", "engineering manager", "distinguished engineer",
    "chief engineer", "lead engineer", "engineering fellow",
    # Sales / non-engineering roles that use "engineer" as a title
    "sales engineer", "solutions engineer", "pre-sales engineer",
    "presales engineer", "account executive", "customer success engineer",
    "field sales", "territory manager", "business development",
    # Pure marketing / recruiting
    "marketing manager", "product marketing", "technical recruiter",
    # Wrong fields that share the "engineer" title
    "network engineer", "sre", "site reliability", "devops engineer",
    "data engineer", "machine learning engineer", "ml engineer",
    "software engineer, backend", "software engineer, frontend",
    "full-stack engineer", "full stack engineer", "cloud engineer",
    "security engineer", "platform engineer",
    # Trades / non-degree roles (his degree is a poor use here)
    "electrician journeyman", "master electrician", "electrical apprentice",
    "cable technician", "hvac technician", "maintenance technician",
    "lineworker", "lineman",
    # Clinical (differentiated from medical-device engineering)
    "registered nurse", "medical technologist", "clinical trial coordinator",
    "clinical research associate", "physician",
    # Short-term / gig
    "3-month contract", "6-month contract", "seasonal position",
    "internship only", "summer intern only",
]

# ── Interest keyword boosters (inform Claude's interest scoring) ──────────────
INTEREST_BOOST_KW = [
    # Early-career signals (matches his level)
    "new grad", "recent graduate", "entry level", "entry-level",
    "engineer i", "engineer 1", "associate engineer", "junior engineer",
    "rotational program", "graduate program", "development program",
    "0-2 years", "0-3 years", "1-3 years",
    # Track 1: Semiconductor / device R&D (his research background)
    "semiconductor", "device physics", "device engineer", "nanoelectronics",
    "graphene", "2d materials", "thin film", "photolithography",
    "cleanroom", "wafer", "fab", "process engineer", "afm",
    "atomic force microscopy", "optical microscopy", "characterization",
    "material characterization", "mems", "photonics",
    # Track 2: Test / QE / validation (his current work)
    "test engineer", "hardware test", "board bring-up", "board bringup",
    "validation engineer", "verification engineer", "quality engineer",
    "quality assurance", "test plan", "test automation",
    "environmental testing", "reliability engineer", "iso 9001", "iso 13485",
    "compliance testing", "regulatory compliance",
    # Track 3: General R&D / systems / EE
    "research engineer", "r&d engineer", "hardware engineer",
    "electronics engineer", "circuit design", "pcb design",
    "analog", "mixed signal", "digital design", "fpga",
    "embedded systems", "firmware", "matlab", "simulink",
    "system composer", "labview", "instrumentation",
    # Industries with strong NYC-area EE presence
    "medical device", "aerospace", "defense", "consumer electronics",
    "telecommunications", "5g", "wireless",
]

# ── NYC metro location tiers (calibrated to Lyndhurst NJ home) ───────────────
# 1 = easy commute or home area
# 2 = reasonable commute (30-60 min door-to-door)
# 3 = outer metro / longer commute (60-90 min, doable but harder)
# 4 = outside metro entirely — decline
# 0 = remote / unknown (treat as neutral — he's already in metro)

AREA_TIERS = [
    # ── Tier 1 — his backyard / prime NYC ──────────────────────────────
    (1, [
        # Bergen / Hudson / Essex County NJ — his immediate area
        "lyndhurst", "rutherford", "east rutherford", "secaucus",
        "kearny", "harrison", "north bergen", "west new york",
        "jersey city", "hoboken", "newark", "belleville",
        "north arlington", "nutley", "clifton",
        # Manhattan
        "manhattan", "new york, ny", "new york city", "midtown",
        "downtown manhattan", "wall street", "financial district",
        # Yonkers (his current employer)
        "yonkers",
    ]),
    # ── Tier 2 — reasonable commute ────────────────────────────────────
    (2, [
        # Outer boroughs
        "brooklyn", "long island city", "astoria", "queens", "bronx",
        # Southern Westchester
        "white plains", "tarrytown", "elmsford", "hawthorne", "mount vernon",
        "new rochelle", "greenburgh", "yorktown heights",
        # Northern/central NJ tech corridor
        "paterson", "wayne", "hackensack", "englewood", "teaneck",
        "morristown", "parsippany", "florham park", "madison, nj",
        "murray hill", "basking ridge", "new providence", "warren, nj",
        "berkeley heights", "summit, nj", "chatham", "livingston",
        "short hills", "millburn", "east hanover", "roseland",
    ]),
    # ── Tier 3 — outer metro, longer commute ────────────────────────────
    (3, [
        # Staten Island
        "staten island",
        # Long Island (Nassau + inner Suffolk)
        "nassau", "bethpage", "melville", "hauppauge", "farmingdale",
        "westbury", "garden city", "great neck", "hicksville",
        "syosset", "plainview", "mineola", "hempstead",
        # Southern CT
        "stamford", "norwalk", "greenwich", "wilton", "danbury",
        "shelton", "trumbull", "westport",
        # Central NJ tech
        "princeton", "somerset", "piscataway", "edison", "new brunswick",
        "bridgewater", "somerville, nj", "raritan",
        # Northern Westchester
        "peekskill", "mount kisco", "ossining", "briarcliff",
    ]),
]

# States outside the metro get Tier 4 by default (unless remote)
METRO_STATE_TOKENS = (" NY", ", NY", " NJ", ", NJ", " CT", ", CT",
                      "NEW YORK", "NEW JERSEY", "CONNECTICUT")

AREA_TIER_LABELS = {
    0: "Remote / Unknown",
    1: "Tier 1 — Short commute",
    2: "Tier 2 — Reasonable commute",
    3: "Tier 3 — Outer metro",
    4: "Tier 4 — Outside NYC metro",
}

# ── Training examples: calibrate AI scoring ───────────────────────────────────
# NOTE: These are SYNTHETIC illustrative examples, not real reviewed jobs.
# As Eric flags his own preferences over time, replace these with actual
# scored examples for better calibration.
TRAINING_EXAMPLES_TEXT = """
CALIBRATION EXAMPLES — illustrative anchors for interest and qualification scoring.
Applicant is early-career (BS+MS ECE 2024, ~1.5 yrs experience), casting wide
across three tracks: semiconductor/device R&D, QE/test/validation, general EE R&D.
Based in Lyndhurst NJ; NYC metro only.

═══ HIGH INTEREST (8-10) ═══════════════════════════════════════════════════════

★9 Q8 | IBM Research — Device Engineer, Semiconductor Materials (Yorktown Heights, NY)
  Why: Direct extension of his 2D nanoelectronics research (graphene / AFM /
  optical microscopy transfers cleanly). IBM Yorktown is a legendary EE R&D site,
  ~45 min from Lyndhurst. Perfect track-1 match.

★9 Q9 | Nokia Bell Labs — Associate Member of Technical Staff, Nanophotonics (Murray Hill, NJ)
  Why: Materials characterization + device physics = his exact skill set. Bell Labs
  is walking distance from Track 2 status, and Murray Hill NJ is a Tier 2 commute.

★9 Q7 | Regeneron — Test Engineer I, Automation & Instrumentation (Tarrytown, NY)
  Why: Test/QE aligned with his current work + Baxter medical-device co-op background.
  Tarrytown is Westchester, Tier 2. Med-device instrumentation = clean fit.

★8 Q8 | Applied Materials — New Grad Process Engineer (Malta, NY or Hillsboro, OR)
  Why: Semiconductor process work matches his research. NEW GRAD program = right level.
  Reduces slightly — Malta NY is upstate (outside metro, Tier 4 penalty), Hillsboro
  OR is out of scope. Would only take if relocating.

★8 Q7 | Con Edison — Associate Electrical Engineer, Substation Design (Manhattan, NY)
  Why: Manhattan = Tier 1, associate level = right entry point, Con Ed is a huge
  local EE employer. Utility work isn't his research area but pays and is stable.

★8 Q6 | Bloomberg — Hardware Test Engineer, Terminal Devices (NYC)
  Why: Manhattan Tier 1, test engineering is his current track, Bloomberg trains
  early-career engineers well. Qualification slightly lower — expects some
  production hardware experience he'd need to grow into.

═══ MEDIUM-HIGH INTEREST (6-7) ═════════════════════════════════════════════════

★7 Q7 | Northrop Grumman — Associate Systems Engineer (Bethpage, NY)
  Why: Solid entry-level defense EE role, Bethpage LI is Tier 3 commute.
  Systems engineering is adjacent to his MathWorks/System Composer experience.
  Reduces because defense clearance requirements can slow onboarding.

★7 Q6 | Panasonic North America — Quality Engineer, Automotive Electronics (Newark, NJ)
  Why: Newark Tier 1, QE role directly matches his current work.
  Reduces on qual side because automotive-QE experience is specific.

★7 Q8 | L3Harris — Test Engineer, Communications Systems (Clifton, NJ)
  Why: Clifton NJ Tier 1 commute, test engineering = current track. L3Harris
  is a strong training environment for early-career EEs.

★6 Q7 | Verizon — Radio Frequency Engineer I, Network Deployment (Basking Ridge, NJ)
  Why: Basking Ridge Tier 2, engineer I = right level. RF is adjacent to but
  not his research area. Would need to learn wireless from scratch.

★6 Q6 | Regeneron — Manufacturing Engineer, Bioprocess Instrumentation (Rensselaer, NY)
  Content interest 8 (instrumentation match), but Rensselaer = Albany area = Tier 4.
  Location penalty drags this to mid-tier.

═══ MEDIUM INTEREST (4-5) ══════════════════════════════════════════════════════

★5 Q6 | MTA — Electrical Engineer, Signal Systems (NYC)
  Content = solid entry-level EE, Manhattan = Tier 1. Reduces because MTA
  procurement / civil-service pace can be frustrating for early-career.

★5 Q7 | Boeing — Associate Electrical Engineer (Seattle, WA)
  Great entry-level content match but Seattle = Tier 4 (outside metro). Would
  require relocation he hasn't signaled interest in.

★4 Q4 | Fluor — Junior Electrical Engineer, Power Distribution (Houston, TX)
  Content acceptable but power-systems is not his focus, Houston = Tier 4.

═══ LOW INTEREST (1-3) ═════════════════════════════════════════════════════════

★2 Q3 | Google — Senior Hardware Engineer, ML Accelerators (NYC)
  Great location, wrong level. "Senior" typically means 5+ years — he's 1.5.

★2 Q4 | Meta — Principal RF Engineer (Menlo Park, CA)
  Wrong level (principal = 10+ yrs) and wrong coast. Filter should drop this.

★2 Q3 | Regeneron — Sales Engineer, Life Sciences Equipment (Tarrytown, NY)
  Sales role using "engineer" title — not R&D or hands-on engineering.

★1 Q2 | Bank of America — Software Engineer, Backend Java (NYC)
  Software engineering, wrong field entirely despite great location.

★2 Q5 | ConEd — Journeyman Electrician (NYC)
  Trade role, not an engineering role. His degree is wasted here.

KEY PATTERNS TO LEARN FROM THESE EXAMPLES:
1. Early-career title (Engineer I, Associate, New Grad, Junior) → boost interest +1
2. Senior / Staff / Principal / Lead / Manager titles → reduce interest by 2-3
   AND reduce qualification by 3 (he does not have the years)
3. Semiconductor / device / materials characterization / AFM → boost +2 (his research)
4. Test / QE / validation / hardware test → boost +1 (his current work)
5. NYC-metro location (Tier 1-2) → boost +1 to +2
6. Outside NYC metro (Tier 4) → reduce interest by 2, regardless of content
7. Software engineering / SRE / DevOps / data engineering → not his field, low interest
8. Sales engineer / solutions engineer / customer success → not R&D, reduce by 3
9. Trade / electrician / technician (non-degreed) → wrong level, reduce by 3
10. Medical-device R&D / instrumentation → boost +1 (Baxter co-op experience)
11. Defense contractors (Northrop, L3Harris, Raytheon, BAE) → neutral to +1
    (solid EE training grounds, though clearance can be a hurdle)
12. Remote roles → neutral (he's already in metro, but no strong preference either way)
"""
