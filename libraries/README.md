# Scargox libraries

Scargox programming language by Vihan Labs: **903 libraries /
8733 functions**, zero install, same set on Linux (full) and on
the Windows x86_64 / macOS arm64 compiler hosts built from the
same self-hosted source (real-runner proof pending, CI included
and not yet green; unsigned SmartScreen/Gatekeeper warnings;
no Mac GUI yet; Mac web single-threaded). Vs Blood (measured
2026-12-27): ahead on lines, binary size, startup, compile and
one-line check (57 ms vs 89 ms); behind on loop (~5%), web
(91-95% sequential close-mode, rough parity concurrent),
default-on safety, users (8,000+ stars vs ~1) and HTTPS serving
(not implemented for Scargox-served sites).

Zero-install standard libraries. Import in one line:

```rust
import "math"
print(clamp(150, 0, 100))
```

Or plain English: `use the math library`.

| Library | Functions | What |
|---|---|---|
| accessibility | 8 | WCAG contrast, readable text, touch targets and alt-text helpers |
| accounting | 8 | profit, ratios, depreciation and invoice helpers |
| accountinganalyzer | 10 | ratios, margins, turnover, break-even, cash conversion, and solvency estimates |
| accountingcalc | 10 | depreciation, ratios, working capital, break-even, and tax estimates |
| accountingchecker | 10 | trial balance, balance sheet, ledger, ratios, depreciation, and variance checks |
| accountingconverter | 10 | working capital, liquidity ratios, depreciation, cost of goods sold, receivables turnover, accrual-to-cash ... |
| accountingestimator | 10 | Accounting estimator helpers for profit margins, liquidity ratios, break-even, depreciation, and turnover e... |
| accountingplanner | 10 | Accounting planner helpers for depreciation, liquidity, margins, break-even, receivables, cash cycle, and s... |
| accountingscheduler | 10 | installments, late fees, accruals, depreciation, invoice aging, proration, tax reserves and fiscal periods |
| accountingtracker | 10 | net income, profit margins, liquidity and leverage ratios, turnover, receivable days, working capital, brea... |
| acoustics | 8 | sound speed, wavelength, decibels, echo and reverberation helpers |
| acousticsanalyzer | 10 | sound speed, wavelength, Sabine reverberation, room modes, Helmholtz resonance, intensity and delay |
| acousticscalc | 9 | speed of sound, wavelength, echo distance, reverberation time, room modes, pipe resonance, Doppler shift, a... |
| acousticschecker | 10 | sound speed, wavelength, RT60, room modes, critical distance and absorption estimates |
| acousticsconverter | 10 | sound speed, wavelength, period, pitch shift, propagation delay and inverse-square intensity conversions |
| acousticsestimator | 10 | speed of sound, wavelength, room modes, Sabine reverberation, Schroeder frequency, critical distance, inten... |
| acousticsplanner | 10 | speed of sound, wavelength, Sabine reverberation, room modes, Schroeder frequency, critical distance and sp... |
| acousticsscheduler | 10 | Acoustics scheduler helpers for sound travel, wavelengths, sample timing, beats, and event slots |
| acousticstracker | 10 | speed of sound, wavelength, time-of-flight ranging, echo distance, Doppler shift, beat frequency, resonator... |
| additive | 8 | addition, series sums and additive adjustments |
| advertising | 8 | CTR, CPC, CPM, conversion, ROAS and campaign budget helpers |
| advertisinganalyzer | 10 | CTR, CPC, CPM, conversion rate, CPA, ROAS, ROI, reach, break-even CPC and impression share for campaign ana... |
| advertisingcalc | 9 | CPM, CPC, CTR, CPA, ROAS, conversion rate, impression share, frequency, and break-even CPC estimates |
| advertisingchecker | 10 | CTR, CPM, CPC, CPA, ROAS, conversion, viewability, frequency and reach estimates for checking ad campaign p... |
| advertisingconverter | 10 | CTR, CPC, CPM, CPA, ROAS, conversion rate, budget and reach estimates |
| advertisingestimator | 10 | Advertising estimator helpers for CPM, CPC, CTR, CPA, ROAS, reach frequency, and estimating impressions, cl... |
| advertisingplanner | 10 | CPM, CPC, CTR, reach, frequency, GRP and budget estimates |
| advertisingscheduler | 10 | daily budgets, spot capacity, CPM, share of voice, pacing, reach frequency and daypart labels |
| advertisingtracker | 10 | Advertising tracker helpers for CTR, conversion, cost, reach, lift and ROAS estimates |
| aerospaceanalyzer | 10 | dynamic pressure, lift, drag, Mach number, stall speed, wing loading, aspect ratio, induced drag, Reynolds ... |
| aerospacecalc | 10 | lift, drag, dynamic pressure, Mach number, stall speed, wing geometry, Reynolds number, specific impulse, a... |
| aerospacechecker | 9 | dynamic pressure, lift, drag, Mach, Reynolds, stall speed, thrust-to-weight, specific impulse, and orbital ... |
| aerospaceconverter | 10 | knots, Mach, altitude, distance, and thrust unit conversions |
| aerospaceestimator | 10 | Aerospace estimator helpers for dynamic pressure, lift, drag, stall speed, wing loading, aspect ratio, Mach... |
| aerospaceplanner | 10 | wing loading, lift, stall speed, endurance, range, climb, turn radius and glide estimates for aircraft miss... |
| aerospacescheduler | 10 | orbital period, ground contacts, downlink volume, task utilization, rate-monotonic bound, slack, response t... |
| aerospacetracker | 10 | circular-orbit speed and period, escape velocity, horizon and slant range, signal delay, Doppler shift, alt... |
| agriculture | 8 | crop yield, seed, fertilizer, irrigation and germination helpers |
| ai | 5 | LLM in few lines (built-in transformer) |
| airports | 8 | runway numbers, wind components and altitude helpers for airports |
| algo | 10 | classic algorithms and complexity helpers |
| anatomy | 8 | body measurements, heart rate, and composition helpers |
| animals | 8 | rough lifespan name by years, speed km/h to m/s, weight class name, gestation text, leg... |
| aquaculture | 8 | pond volume, stocking, biomass, feed, survival, growth and dissolved-oxygen helpers |
| archive | 10 | archive format names, entry paths and compression size helpers |
| asciicharts | 10 | text bar, column and sparkline charts from numbers |
| astronomy | 9 | space distances, orbits, stars and the Moon |
| astrophysicsanalyzer | 10 | luminosity, flux, orbits, blackbody radiation, and stellar limits |
| astrophysicscalc | 10 | escape and orbital velocity, Kepler period, Schwarzschild radius, stellar luminosity, Wien peak, Hubble flo... |
| astrophysicschecker | 10 | black-hole, star, orbit, distance and radiation estimates in solar and everyday units |
| astrophysicsconverter | 10 | Astrophysics converter helpers for distances, stellar sizes, redshift, photon energy, and thermal energy |
| astrophysicsestimator | 10 | escape and orbital velocity, orbital period, Schwarzschild radius, stellar luminosity, flux, Wien peak, Hub... |
| astrophysicsplanner | 10 | parallax distance, light travel time, stellar luminosity, Wien peak, escape velocity, Kepler orbital period... |
| astrophysicsscheduler | 10 | airmass, exposure time for target SNR, slew and block overheads, observable window, cadence, duty cycle, an... |
| astrophysicstracker | 10 | orbital motion, gravity, redshift, Hubble distance, and stellar radiation estimates using SI units unless n... |
| athletics | 8 | running pace, speed, race prediction, VO2 max, heart-rate and scoring helpers |
| attendance | 8 | percent present, absent count, classes needed to reach target percent, classes can miss... |
| audio | 7 | WAV tones and melodies (22050 Hz, 16-bit mono) |
| auditinganalyzer | 10 | materiality, audit risk, projected misstatement, monetary-unit and attribute sampling, and anomaly scoring |
| auditingcalc | 10 | materiality benchmarks, performance materiality, clearly trivial threshold, attribute and monetary unit sam... |
| auditingchecker | 10 | materiality, audit risk model, monetary unit sampling, projected misstatement, variance and interest recalc... |
| auditingconverter | 10 | materiality benchmarks, monetary-unit and attribute sampling, projected and upper misstatement, tainting, a... |
| auditingestimator | 10 | Auditing estimator helpers for materiality, tolerable and projected misstatement, sampling, and audit risk |
| auditingplanner | 10 | materiality, audit risk, attribute and monetary-unit sampling, projected misstatement and hours estimates |
| auditingscheduler | 10 | auditor utilization, staffing, backlog clearance, adherence, duration estimates, risk priority, slack, over... |
| auditingtracker | 10 | materiality, sampling projection, exception rates, audit risk model, and finding severity for tracking audi... |
| automotiveanalyzer | 10 | engine displacement, compression, torque, power, fuel use, braking, gearing, piston speed, battery runtime,... |
| automotivecalc | 10 | fuel use, range, engine size, power, gearing speed, and braking distance |
| automotivechecker | 10 | vehicle inspection helpers - tread depth, brake pad life, battery voltage, oil change, tyre pressure, coola... |
| automotiveconverter | 10 | fuel economy, power, torque, pressure, speed and displacement conversions |
| automotiveestimator | 10 | labor and parts costs, paint and materials, tax, depreciation, and repair-vs-replace estimates |
| automotiveplanner | 10 | trip time and fuel, EV charging, maintenance due, tyre wear, loan and total ownership cost estimates |
| automotivescheduler | 10 | service due dates, trip timing, fuel stops, workshop slot and maintenance planning estimates |
| automotivetracker | 10 | trip speed, ETA, fuel use and cost, device battery life, ping rate, idle fuel, and geofence distance |
| aviation | 10 | flight speeds, altitudes, time, fuel and airport codes |
| backup | 9 | backup names, schedules, retention and storage helpers |
| banking | 17 | simple interest/amount, compound interest/amount, FD maturity approx (quarterly compoun... |
| barcode | 10 | EAN-13, UPC-A and EAN-8 check digits, validation and formatting |
| basketball | 8 | scoring, shooting percentages, possessions and efficiency helpers |
| battery | 16 | backup hours, charging time, usable energy by depth of discharge, series/parallel helpe... |
| beekeeping | 8 | honey yield, feeding, varroa mite and colony health helpers |
| biochemistryanalyzer | 10 | Beer-Lambert concentration, calibration factor, enzyme activity, unit conversions, Friedewald LDL, anion ga... |
| biochemistrycalc | 10 | enzyme kinetics, spectrophotometry, dilution, oxygen binding, inhibition and DNA melting estimates |
| biochemistrychecker | 10 | enzyme kinetics, buffers, Beer-Lambert, dilution, and purification checks |
| biochemistryconverter | 10 | molarity, dilutions, pH, enzyme kinetics, DNA/protein estimates |
| biochemistryestimator | 10 | enzyme kinetics, spectrophotometry, DNA/protein estimates, primer Tm, GC content, and dilutions |
| biochemistryplanner | 10 | dilutions, molarity, absorbance, enzyme kinetics, primer estimates, centrifugation, and PCR yield |
| biochemistryscheduler | 10 | PCR and assay timing, batch throughput, stagger intervals, thawing, and reagent planning for lab runs |
| biochemistrytracker | 10 | enzyme kinetics, absorbance, DNA/protein concentration, dilution and centrifuge conversions |
| biologyanalyzer | 10 | helpers for growth, DNA, population, diversity, enzyme kinetics and sequence estimates |
| biologycalc | 9 | DNA content, Hardy-Weinberg, growth, PCR and dilution estimates |
| biologychecker | 10 | Biology checker helpers for DNA/RNA concentration, GC content, melting temperature, purity, PCR yield, codo... |
| biologyconverter | 10 | DNA amount, protein mass, cell density, centrifuge force, dilution, and DNA length conversions |
| biologyestimator | 10 | population growth, Hardy-Weinberg, PCR, cell counts, enzyme kinetics, dilution, DNA mass, and basal metabol... |
| biologyplanner | 10 | Biology planner helpers for growth, dilution, PCR, genetics, and spaced revision planning |
| biologyscheduler | 10 | incubation and feeding times, passage and batch counts, media volume, technician hours, and lab shift load |
| biologytracker | 10 | population growth, diversity, genetic drift, body mass and metabolic estimates for field and lab tracking |
| birds | 16 | wingspan class, flight-speed conversions, egg incubation, migration, beak type and dawn... |
| birthdayanalyzer | 10 | age, countdowns, birthday-paradox odds, zodiac and life-path numbers, generation and weekday of birth |
| birthdaycalc | 10 | age on a date, countdown to the next birthday, birthday-paradox probability, and lifetime counters |
| birthdaychecker | 10 | day-of-year, days until next birthday, age, life totals, zodiac sign, birthstone, and leap years |
| birthdayconverter | 10 | age, birth year, day of year, countdown, zodiac sign, and birthday paradox estimates |
| birthdayestimator | 10 | shared-birthday probabilities, people needed, age and days-until-birthday estimates |
| birthdayplanner | 10 | Birthday planner helpers for cake, guests, seating, drinks, food, balloons, ice, and party budget estimates |
| birthdayscheduler | 10 | countdowns, ages, reminder dates, zodiac signs, milestone checks, and birthday-paradox odds |
| birthdaytracker | 10 | countdowns, ages, milestones, collision odds, and party budgeting |
| bits | 8 | single-bit checks and power-of-two helpers |
| bookmarks | 10 | save, clean, search and organise web bookmarks as title/url entries |
| books | 8 | reading days from pages and pages per day, progress percent, approx words (pages x 250;... |
| botany | 8 | plant growth, leaf, germination, spacing, irrigation and biomass helpers |
| branding | 8 | brand name, handle, hashtag, tagline and colour helpers |
| brandinganalyzer | 10 | awareness, NPS, equity, share of voice, sentiment, retention, brand value, logo contrast, and health grade |
| brandingcalc | 10 | NPS, recall, share of voice, CPM, brand lift, royalty-relief brand value, sentiment, awareness index and pr... |
| brandingchecker | 9 | consistency, colour contrast, logo clear space and size, recall lift, name length, 60-30-10 palette balance... |
| brandingconverter | 10 | recall, awareness lift, NPS, share of voice, logo scaling and orientation, type scale, colour tint, safe ma... |
| brandingestimator | 9 | brand value, package cost, share of voice, recall, premium pricing, CPM, health index, reach and strength l... |
| brandingplanner | 10 | awareness, NPS, share of voice, brand equity, CPM, CAC, lift, reach, consistency and health grade |
| brandingscheduler | 10 | post spacing, content mix, engagement decay, slot scoring, campaign length, timezone shifting and consisten... |
| brandingtracker | 10 | awareness, recall, share of voice, sentiment, engagement and campaign ROI estimates |
| bridges | 8 | span, load, moment, deflection and deck helpers for simple bridge estimates |
| budgeting | 8 | income, spending, savings and goal helpers |
| budgetinganalyzer | 10 | Budgeting analyzer helpers for savings, variance, allowances, emergency funds, and debt ratios |
| budgetingcalc | 10 | 50/30/20 rule, savings rate, emergency fund, envelope and goal planning |
| budgetingchecker | 10 | savings rate, expense ratios, 50/30/20 targets, variance, daily limits, emergency fund cover, debt burden, ... |
| budgetingconverter | 10 | period conversions, savings and spending ratios, and budget allocation |
| budgetingestimator | 10 | savings targets, budget ratios, emergency funds, allowances and balance projections |
| budgetingplanner | 9 | income allocation, savings rate, expense ratios, emergency fund, and goal timelines |
| budgetingscheduler | 10 | daily allowances, pacing, savings schedules, projections, and budget status |
| budgetingtracker | 10 | Budgeting tracker helpers for remaining budget, spending pace, savings rate, projections, and daily allowances |
| calculus | 10 | derivatives, integrals, slopes, series and numeric estimates |
| camping | 8 | water, food, tents, hiking time, pack weight, sleeping bag, altitude temperature and calories helpers |
| cardiologyanalyzer | 10 | blood pressure, cardiac output, ejection fraction, QTc and vascular resistance estimates |
| cardiologycalc | 10 | cardiology estimates - blood pressure, cardiac output/index, ejection fraction, QTc, LDL and heart-rate tar... |
| cardiologychecker | 10 | blood pressure, cardiac output, ejection fraction, corrected QT, cholesterol and body surface area estimates |
| cardiologyconverter | 10 | pressure, ECG intervals, cardiac output, ejection fraction, lipids and body surface area conversions |
| cardiologyestimator | 10 | blood pressure, stroke volume, cardiac output, ejection fraction, QTc and vascular resistance estimates |
| cardiologyplanner | 10 | heart-rate zones, blood pressure, BMI, cardiac output, ejection fraction and QTc estimates |
| cardiologyscheduler | 10 | clinic slot capacity, utilisation, no-show overbooking, waiting time, urgent reserves, echo lab throughput ... |
| cardiologytracker | 10 | blood pressure, heart rate, QTc, cardiac output and ejection fraction estimates |
| cards | 10 | rank name (1-13), suit name (0-3), card text, blackjack value, face-card and ace checks... |
| carpentry | 15 | board feet, plank count for an area, wood volume, screw spacing count, shelf load name,... |
| cart | 10 | shopping cart totals, discounts, tax, shipping and coupons |
| ceramics | 8 | shrinkage, absorption, glaze and clay quantity helpers for pottery |
| charts | 9 | bar width percent/px of max, nice axis tick step, pie slice degrees/percent, line point... |
| chat | 8 | message length name from trimmed byte length, approximate typing seconds from character... |
| chemicalanalyzer | 10 | molarity, dilution, Beer-Lambert absorbance, ppm, yield, mass and titration calculations |
| chemicalcalc | 10 | chemistry helpers for moles, molarity, dilution, pH, gas laws, yield and concentration conversions |
| chemicalchecker | 9 | molarity, dilution, yield, absorbance, colligative properties, osmotic pressure and pH class |
| chemicalconverter | 10 | catalytic converter efficiency, space velocity, residence time, pressure drop, precious metal loading and l... |
| chemicalestimator | 10 | moles, molarity, dilution, yield, composition, ideal gas and ppm estimates |
| chemicalplanner | 10 | moles, molarity, dilution, yield, titration and reaction planning estimates |
| chemicalscheduler | 9 | batch cycle time, reactor capacity, makespan, utilization, changeover, storage buffer and schedule status f... |
| chemicaltracker | 10 | stock supply, reorder points, safety stock, concentration, dilution, storage use and expiry status |
| chemistry | 10 | pH, moles, molarity, gases and common elements |
| chess | 10 | squares, pieces, colours and simple move checks |
| childcareanalyzer | 10 | staffing ratios, occupancy, tuition, space, supplies, meals, and waitlist estimates |
| childcarecalc | 10 | childcare cost, staff ratio, nap, feeding, and capacity estimates for nurseries and daycare centres |
| childcarechecker | 10 | Childcare checker helpers for staff ratios, room capacity, supplies, fees, and safety checklist scoring |
| childcareconverter | 10 | formula volume, child weight and height, caregiver ratios, dosing, temperature, BMI and sleep guidance conv... |
| childcareestimator | 10 | Childcare estimator helpers for tuition costs, staff ratios, capacity, staffing needs, diapers, meals, supp... |
| childcareplanner | 10 | staffing ratios, tuition costs, supplies, capacity, waitlists, subsidies and age groups |
| childcarescheduler | 10 | staff ratios, capacity, child-hours, nap cots, meals, late fees, and occupancy |
| childcaretracker | 10 | Childcare tracker helpers for staff ratios, attendance, fees, meals, naps, feeds and room capacity |
| circuits | 8 | Ohm's law, resistance, power and energy helpers for electric circuits |
| cleaninganalyzer | 9 | Cleaning analyzer helpers for dilution, chemical use, coverage, water, cost, productivity and cleaning qual... |
| cleaningcalc | 10 | dilution ratios, chemical dosing, coverage, time, staffing and cost estimates |
| cleaningchecker | 10 | area, cleaning time, staffing, chemical dilution and cost, checklist scoring, and inspection grades |
| cleaningconverter | 9 | dilution ratios, concentrate and water amounts, bleach ppm, coverage, detergent dose and diluted cost |
| cleaningestimator | 10 | Cleaning estimator helpers for labour time, crew size, dilution, supplies and job pricing |
| cleaningplanner | 10 | Cleaning planner helpers for time, staffing, dilution, cost, rotation, and progress estimates |
| cleaningscheduler | 10 | cleaning time, crew hours, visit frequency, costs, supplies and due-date urgency |
| cleaningtracker | 10 | cleaning schedule, time, dilution, supply and progress helpers |
| cli | 10 | parse command-line flags, values and positional arguments from text |
| climatology | 8 | climate normals, degree days, lapse rate and aridity helpers |
| climbing | 8 | fall factor, rope length, pace, calories, quickdraws, French grades and hangboard load |
| coatings | 8 | paint coverage, film thickness and mixing maths |
| color | 12 | hex/rgb/hsl conversion, mix, lighten, darken |
| compost | 8 | C:N ratio, moisture balance, pile volume and heat phase helpers |
| config | 8 | simple key=value settings text (INI/TOML-lite) |
| control | 8 | PID, deadband, slew, smoothing and on/off control helpers |
| cooking | 10 | recipe scaling, kitchen measures, oven and doneness helpers |
| countries | 8 | country name, ISO3 code, calling code, currency code, continent and capital from an ISO... |
| credit | 10 | credit cards, scores and debt maths |
| cricket | 10 | batting, bowling and match run-rate helpers |
| crypto | 7 | SHA-256, base64, hex, UUID (pure Scargox) |
| csv | 5 | simple comma-separated values |
| cycling | 8 | speed, gearing, cadence, power, calories and climb helpers |
| data | 18 | stack, queue, set, priority queue (whole numbers) |
| dates | 10 | calendar dates, weekdays, add days (YYYY-MM-DD) |
| deck | 10 | playing-card helpers for a standard 52-card deck (cards numbered 0-51) |
| dentistry | 8 | DMFT, plaque, pocket depth, anaesthetic dose and FDI tooth numbering helpers |
| dentistryanalyzer | 10 | DMFT, plaque and bleeding percentages, attachment loss, crown-to-root and bone loss, Tanaka-Johnston and Bo... |
| dentistrycalc | 10 | DMFT, plaque and bleeding scores, attachment level, lidocaine limits, Bolton ratio, ANB angle and periodont... |
| dentistrychecker | 10 | DMFT, plaque and bleeding indices, attachment level, bone loss, Bolton ratio, anaesthetic limit, file diame... |
| dentistryconverter | 10 | tooth numbering, anaesthetic and fluoride conversions, and clinical indices |
| dentistryestimator | 10 | treatment cost, anesthetic dosing, plaque and DMFT indices, probing, implant healing, and appointment time ... |
| dentistryplanner | 10 | chair scheduling, fees and insurance share, recall planning, DMFT and plaque scores, and lidocaine carpule ... |
| dentistryscheduler | 9 | Dentistry scheduler helpers for appointment slots, chair use, recall timing, waitlist priority, and no-show... |
| dentistrytracker | 10 | DMFT/decay indices, plaque and bleeding scores, hygiene adherence, recall intervals, and chair-time estimates |
| dermatologyanalyzer | 10 | lesion area and growth, ABCDE, SCORAD, PASI, DLQI bands, UV dose timing, sunscreen and fingertip-unit amoun... |
| dermatologycalc | 10 | body surface area, SCORAD and PASI severity scores, sunscreen and fingertip-unit amounts, isotretinoin cumu... |
| dermatologychecker | 10 | PASI, body surface area, SCORAD, DLQI, sunscreen dosing, cumulative isotretinoin and lesion ABCDE scoring e... |
| dermatologyconverter | 10 | body surface area, sunscreen and topical dosing, UV exposure, concentrations, lesion area, and severity scores |
| dermatologyestimator | 10 | body surface area, burn extent, topical and sunscreen amounts, UV protection, PASI region score, lesion are... |
| dermatologyplanner | 10 | body surface area, sunscreen amount, SPF time, isotretinoin dosing, PASI and DLQI scoring, phototherapy esc... |
| dermatologyscheduler | 10 | clinic slots, waits, follow-up and skin-check intervals, phototherapy, patch tests, procedures and biopsy t... |
| dermatologytracker | 9 | PASI/EASI-style severity, body surface area, lesion change, sunscreen and treatment adherence estimates |
| deserts | 8 | desert climate, water, sand and travel helpers |
| dietetics | 8 | BMI, BMR/TDEE, macro calories, protein, water and ideal-weight helpers |
| dns | 8 | record type name from its numeric code (A/NS/CNAME/SOA/PTR/MX/TXT/AAAA/SRV/NAPTR/DNAME/... |
| dotenv | 10 | parse and edit .env KEY=value settings text |
| drones | 17 | approximate flight time from battery capacity and hover current, theoretical range from... |
| ecologyanalyzer | 10 | tree basal area, allometric biomass and carbon, species-area and mark-recapture estimates, and community si... |
| ecologycalc | 10 | population density and growth, species diversity, mark-recapture estimates, productivity, trophic energy tr... |
| ecologychecker | 9 | species density, mark-recapture population, species-area estimate, Simpson diversity, trophic efficiency, c... |
| ecologyconverter | 10 | carbon and CO2 equivalents, biomass carbon storage, productivity and land-area unit conversions |
| ecologyestimator | 10 | basal area, tree biomass and carbon, mark-recapture, diversity, leaf area, growth and habitat edge estimates |
| ecologyplanner | 10 | species richness, diversity indices, habitat area, carbon storage, and restoration estimates |
| ecologyscheduler | 9 | detection-probability survey planning, trap-night and transect effort, seasonal windows, weather buffers, a... |
| ecologytracker | 10 | population and species density, Simpson diversity, tree biomass and carbon, canopy cover, seedling survival... |
| ecommerceanalyzer | 10 | conversion rate, AOV, ROAS, cart abandonment, revenue, LTV, CAC, return rate, profit per order |
| ecommercecalc | 10 | discounted and taxed prices, cart totals, margins, conversion, acquisition cost, lifetime value, and shippi... |
| ecommercechecker | 10 | conversion, cart abandonment, order value, checkout, refunds, discounts, stock and store health |
| ecommerceconverter | 10 | conversion rate, order value, ROAS, break-even CPC, fees, discounts, currency and lifetime value estimates |
| ecommerceestimator | 10 | Ecommerce estimator helpers for conversion, revenue, ad spend, cart recovery, and customer value |
| ecommerceplanner | 10 | revenue, margin, conversion, AOV, ROAS, inventory, break-even, shipping and lifetime value estimates |
| ecommercescheduler | 10 | Ecommerce scheduler helpers for order slots, staffing, cutoffs, utilization, and backlog clearing |
| ecommercetracker | 10 | Ecommerce tracker helpers for conversion, revenue, acquisition, returns, margin, and inventory estimates |
| education | 8 | marks, grades, GPA, attendance and study helpers |
| eldercareanalyzer | 10 | creatinine clearance, frailty, ADL independence, hydration, protein, BMI, corrected calcium, polypharmacy, ... |
| eldercarecalc | 10 | kidney function, nutrition needs, frailty and pressure-ulcer/mobility risk scores, and care-cost planning f... |
| eldercarechecker | 10 | kidney function, hydration, protein, medication adherence, frailty, fall risk, mobility, independence, care... |
| eldercareconverter | 10 | glucose, A1c, temperature, weight, fluids, kidney function, medication supply, and care cost conversions |
| eldercareestimator | 10 | home and facility care costs, care hours, fall risk, nutrition, hydration, medication cost, savings runway,... |
| eldercareplanner | 10 | home-care costs, medication supply, fall and burnout risk, hydration, ramps, affordability and care levels |
| eldercarescheduler | 10 | medication timing, pill supply, visit hours, care cost, adherence, coverage, respite, and caregiver travel |
| eldercaretracker | 10 | medication adherence and supply, hydration, BMI, weight change, sleep efficiency, ADL independence, weekly ... |
| electricalanalyzer | 10 | Ohm's law, power, resistance networks, reactance, resonance and wire loss estimates |
| electricalcalc | 10 | Ohm's law, power, resistance, voltage drop, reactance, and resonance estimates |
| electricalchecker | 10 | copper wire resistance, voltage drop, load current, breaker sizing, fault currents and insulation test status |
| electricalconverter | 10 | buck/boost duty cycle and output voltage, efficiency, power loss, inductor and capacitor ripple, switching ... |
| electricalestimator | 10 | load, wire, conduit, breaker, voltage drop, and labor estimates |
| electricalplanner | 10 | load currents, voltage drop, breaker sizing, cable derating, conduit fill, demand load, energy use and powe... |
| electricalscheduler | 10 | demand, peak/valley tariffs, staggered starts, timers, duty cycles and battery backup scheduling |
| electricaltracker | 10 | current, power, energy, cost, voltage drop, wire resistance, breaker load, apparent and three-phase power, ... |
| electricity | 10 | voltage, current, resistance, power, energy and bills |
| electromagnetismanalyzer | 10 | Coulomb force, fields, potential, capacitance, stored energy, Lorentz force, LC resonance and skin depth in... |
| electromagnetismcalc | 10 | Coulomb force, fields, capacitance, inductance, resonance, reactance and skin depth (SI units) |
| electromagnetismchecker | 10 | Coulomb force, fields, potential, capacitance, reactance, resonance and wavelength estimates |
| electromagnetismconverter | 10 | Electromagnetism converter helpers for magnetic field, flux, magnetomotive force, and electrostatic potenti... |
| electromagnetismestimator | 10 | Electromagnetism estimator helpers for Coulomb forces, fields, capacitance, inductance, resonance, skin dep... |
| electromagnetismplanner | 10 | electric and magnetic fields, Coulomb and Lorentz forces, solenoid inductance, capacitance, LC resonance, w... |
| electromagnetismscheduler | 10 | pulse timing, duty cycle, average power, energy, LC resonance, charge/ramp times and cooling intervals for ... |
| electromagnetismtracker | 10 | Coulomb force, fields, potential, charged-particle gyromotion, E x B drift, flux, induced EMF, LC resonance... |
| electronicsanalyzer | 10 | sampling, FFT, aliasing, ENOB, distortion, power, resonance, Q factor and rise time estimates |
| electronicscalc | 10 | Ohm's law, power, resistor networks, voltage divider, LED resistor, reactance and LC resonance |
| electronicschecker | 10 | Ohm's law, dividers, reactance, RC cutoff, LED resistors, battery runtime and wire voltage drop estimates |
| electronicsconverter | 10 | Electronics converter helpers for buck, boost, and flyback duty cycle, inductor and capacitor sizing, effic... |
| electronicsestimator | 10 | voltage drop, power, resistance, reactance, resonance, battery runtime and LED resistor estimates |
| electronicsplanner | 10 | Ohm's law, resistor networks, voltage dividers, RC timing, LED resistors, battery runtime and reactance est... |
| electronicsscheduler | 10 | task utilization, rate-monotonic bound, slack, timer ticks, PWM duty, watchdog timeout and jitter estimates |
| electronicstracker | 9 | battery life, ping rate, data use, GPS accuracy, signal, solar charging and battery level estimates |
| email | 8 | domain and local part of an address, stricter looks-like-email check (one @, dotted dom... |
| embedded | 8 | UART byte time at 8N1 (10 bits per byte), PWM duty percent, timer tick and counts from... |
| encoding | 11 | Caesar/ROT13, Morse, binary, Roman numerals |
| events | 8 | scheduling, capacity and ticket helpers for events |
| evolutionanalyzer | 10 | allele frequencies, Hardy-Weinberg, selection, drift, divergence and dN/dS |
| evolutioncalc | 10 | Evolution calculation helpers for allele frequencies, selection, drift, mutation, and divergence estimates |
| evolutionchecker | 10 | allele frequencies, Hardy-Weinberg expectations, effective population size, inbreeding, fitness, selection,... |
| evolutionconverter | 10 | generations, mutation, divergence time, effective population, heterozygosity, fixation and drift estimates |
| evolutionestimator | 10 | Evolution estimator helpers for allele frequencies, Hardy-Weinberg proportions, effective population size, ... |
| evolutionplanner | 10 | relative fitness, selection, allele frequencies, drift, mutation and inbreeding estimates |
| evolutionscheduler | 10 | mutation and sigma decay schedules, elite/offspring counts, tournament selection pressure, evaluation budge... |
| evolutiontracker | 10 | Evolution tracker helpers for allele frequencies, genetic drift, selection, mutation, and heterozygosity ov... |
| exams | 15 | score with negative marking, accuracy percent, attempts needed, percentile from rank/to... |
| farming | 10 | acre/hectare/bigha approx conversions (bigha varies by state; approx 1 bigha = 0.625 ac... |
| festivalanalyzer | 10 | crowd density, capacity, break-even tickets, staffing, gate clearance, parking, water, waste, ticket revenu... |
| festivalcalc | 10 | Festival planning helpers for crowd capacity, ticket break-even, food stalls, toilets, water, power, staffi... |
| festivalchecker | 10 | Festival checker helpers for countdowns, budgets, capacity, crowd density, and facilities needed |
| festivalconverter | 10 | countdowns, dates, durations, seasons, time-zone shifts and ticket totals |
| festivalestimator | 10 | attendance, budget, ticket pricing, break-even, toilets, water, food stalls, security, profit and crowd den... |
| festivalplanner | 10 | attendance, ticket revenue, break-even, staffing, stalls, toilets, power, waste, parking and food estimates |
| festivalscheduler | 10 | Festival scheduler helpers for programme timing, capacity, entry flow, staffing, stalls, and ticket break-e... |
| festivaltracker | 10 | countdown, crowd density and occupancy, ticket revenue, per-attendee budget, food stall and toilet counts, ... |
| files | 5 | read/write helpers |
| finance | 8 | interest, EMI, SIP and margin maths |
| firstaid | 8 | CPR checks, triage scores, vital-sign and fluid helpers (educational, not a substitute for emergency care) |
| fishing | 8 | fish weight, tackle sizing, catch rate and yield helpers |
| fitness | 9 | BMI, heart rate, calories, pace and training helpers |
| flights | 9 | flight hours from distance and speed, baggage excess and fee, seat pitch comfort, timez... |
| fluidflow | 8 | pipe flow, velocity, Reynolds number and pressure helpers (SI units) |
| fluidsanalyzer | 10 | pipe flow velocity, Reynolds number, pressures, viscosity, and Darcy-Weisbach pressure drop |
| fluidscalc | 10 | Reynolds number, pressure, flow rate, head loss, drag and open-channel flow (SI units) |
| fluidschecker | 10 | Reynolds, pressure, continuity, pipe loss, open-channel flow, Mach and cavitation estimates |
| fluidsconverter | 10 | volume, flow rate, pipe flow and density conversions between metric and US units |
| fluidsestimator | 10 | flow rates, pipe sizing, Reynolds number, pressure drop, head, velocity, viscosity and pump power estimates |
| fluidsplanner | 10 | flow, tank fill time and supply, pipe velocity and volume, Reynolds number, pressure head, and pump power e... |
| fluidsscheduler | 10 | tank fill/drain timing, pump energy, batch counts, residence time, slack and utilization for scheduling flu... |
| fluidstracker | 9 | daily hydration goals, intake progress, fluid balance, body-mass deficit, and sweat rate estimates |
| football | 8 | points, goal difference, per-game rates, percentages, league zone and xG conversion hel... |
| forestry | 8 | tree volume, basal area, stocking, carbon and harvest helpers |
| fractions | 10 | simplify, add, subtract, multiply, divide and compare fractions |
| gamekit | 8 | health bars, XP levels, ranks for games |
| gardening | 8 | plant spacing, watering, germination, compost, pots, fertilizer, yield and harvest timi... |
| genetics | 10 | DNA sequence helpers for validation, complement, GC content, transcription and codons |
| geo | 8 | distance and bearing between places, plus trig |
| geology | 8 | mineral hardness, density, porosity, grain size and earthquake helpers |
| glaciology | 8 | ice thickness, flow, melt, flotation and sea-level helpers |
| grades | 10 | marks, letter grades, GPA, CGPA and result helpers |
| gradients | 10 | CSS gradients, hex color mixing, palettes and stops |
| grammar | 16 | English word forms, articles and sentence helpers |
| graph | 10 | places and connections, shortest hop counts |
| hash | 6 | fast fingerprints (FNV-1a, djb2, CRC32, Adler-32) |
| health | 10 | body mass, calories, heart rate, water, sleep and blood pressure helpers |
| hearing | 8 | decibel, sound pressure, intensity, hearing-loss and safe-exposure helpers |
| hindi | 10 | Devanagari digits, Hindi words, months, days and greetings |
| history | 9 | century, decade, years ago, era, roman century and generation helpers (era and generati... |
| holidays | 10 | fixed-date holidays (India + international) and Easter |
| horticulture | 8 | planting, watering, feeding and light helpers for growers |
| hospitality | 8 | hotel room bills, occupancy, RevPAR, tips and guest helpers |
| htmltools | 10 | escape, strip, build and inspect HTML safely |
| http | 4 | fetch web pages and APIs (HTTPS, cert verified) |
| hydraulics | 8 | pressure, flow, cylinder and pump calculations in SI units |
| hydraulicsanalyzer | 10 | Hydraulics analyzer helpers for pressure, cylinder force and speed, pump power, Reynolds number, pipe head ... |
| hydraulicscalc | 10 | pressure head, pipe flow, friction loss, pump power, cylinder force, tank and orifice sizing (SI units) |
| hydraulicschecker | 10 | cylinder force and areas, piston speeds, hydraulic power, pump flow, motor torque, pipe velocity and pressu... |
| hydraulicsconverter | 10 | pressure, flow, cylinder force and speed, hydraulic power, and motor torque and speed conversions |
| hydraulicsestimator | 10 | Hydraulics estimator helpers for cylinder force, flow, pipe sizing, pressure drop, pump and motor sizing, t... |
| hydraulicsplanner | 10 | pipe flow, pressure drop, pump power, cylinder force and speed, accumulator sizing and flow regime estimates |
| hydraulicsscheduler | 10 | Hydraulics scheduler helpers for pump run times, cycle volumes, duty cycles, pressure drop, and energy esti... |
| hydraulicstracker | 9 | Hydraulics tracker helpers for cylinder force, flow, speed, pressure, hose velocity, and power estimates |
| hydropower | 8 | turbine power, energy, flow/head sizing, efficiency and reservoir storage helpers |
| i18n | 7 | numbers in words, Hindi digits, "time ago" text |
| ids | 10 | make, parse, validate and increment readable identifiers |
| image | 7 | make and edit PPM pictures (P3 text format) |
| insects | 8 | insect identification, development, population and colony helpers |
| insurance | 14 | premium by sum insured and rate per 1000, claim payout after deductible (optionally cap... |
| interioranalyzer | 10 | Interior analyzer helpers for room area, volume, paint, flooring, tiles, lighting, window ratio and space c... |
| interiorcalc | 10 | Interior calculation helpers for room area, paint, flooring, tiles, wallpaper, curtains, lighting, baseboar... |
| interiorchecker | 10 | room area, furniture fit, walkway clearance, door swing, paint, flooring, rug coverage, lighting and TV dis... |
| interiorconverter | 10 | room area and length unit conversions plus paint, wallpaper, tile, flooring, lighting and curtain quantity ... |
| interiorestimator | 10 | paint, flooring, tiles, wallpaper, curtains, lighting, carpet, skirting, ceiling panels and total project cost |
| interiorplanner | 10 | room area, paint, flooring, tiles, wallpaper, curtains, lighting and layout estimates |
| interiorscheduler | 10 | task duration, crew sizing, finish dates, float, buffers, progress and schedule variance for interior fit-o... |
| interiortracker | 10 | room area, paint, flooring, tiles, wallpaper, lighting, budget and project progress estimates |
| inventory | 10 | stock levels, reorder, value and storage helpers |
| investing | 8 | CAGR, yield, valuation, risk and portfolio helpers |
| investinganalyzer | 10 | valuation ratios, returns, cash flow, CAGR, Graham value and margin of safety |
| investingcalc | 10 | compound growth, CAGR, ROI, yield, valuation, SIP and risk-adjusted return estimates |
| investingchecker | 10 | compound growth, SIP needed, CAGR, real return, fees, yield, valuation and risk checks |
| investingconverter | 10 | compound growth, CAGR, dividend yield, P/E, ROI, inflation-adjusted value, bond price, and rule-of-72 estim... |
| investingestimator | 10 | compound growth, SIP planning, CAGR, real returns, yield, valuation and allocation estimates |
| investingplanner | 10 | compound growth, SIP value and required monthly saving, CAGR, doubling time, real return, inflation-adjuste... |
| investingscheduler | 10 | SIP and lump-sum growth, target contributions, step-ups, rebalancing, and savings-rate checks |
| investingtracker | 10 | growth, SIP goal planning, returns, allocation, rebalancing, dividends, costs and inflation-adjusted return |
| invoicing | 10 | subtotal from quantity and rate, discount and tax amounts, grand total (tax on discount... |
| iot | 9 | sensor readings and interval, data MB per day/month (1 MB = 1000000 bytes), approximate... |
| irrigation | 8 | water volume, application rate, runtime and soil-moisture helpers |
| islands | 8 | island area, coastline, density, ferry, freshwater lens and sea-level helpers |
| itineraryanalyzer | 10 | Itinerary analyzer helpers for travel time, budget, pace, slack, detours, and connection risk |
| itinerarycalc | 9 | travel time, budgets, pacing, buffers, arrival times, and trip costs |
| itinerarychecker | 10 | Itinerary checker helpers for travel time, buffers, connections, budgets, pacing, and slack |
| itineraryconverter | 10 | layover, travel time, trip cost, pace and schedule conversions |
| itineraryestimator | 10 | trip cost, daily budget, travel time, pace and lodging estimates |
| itineraryplanner | 10 | Itinerary planner helpers for trip costs, travel time, pacing, buffers, and savings targets |
| itineraryscheduler | 10 | trip length, travel time, buffers, arrival and departure timing, slack, pace, and daily budget estimates |
| itinerarytracker | 10 | trip cost, pacing, travel time, layovers, budget use, and schedule slack |
| journalism | 8 | reading time, headline, byline, slug, quote and fact-check helpers |
| json | 5 | parse JSON text into dict / read nested values |
| jwt | 10 | read and build unsigned JSON Web Tokens (structure and claims; no signing) |
| landscaping | 8 | lawn, mulch, soil, planting, slope, wall, watering and paver helpers |
| landscapinganalyzer | 10 | Landscaping analyzer helpers for mulch, soil, sod, planting, irrigation, fertilizer, walls, seed, slope, an... |
| landscapingcalc | 10 | lawn area, mulch, sod, soil, gravel, fertilizer, seed, retaining wall blocks, edging and tree spacing estim... |
| landscapingchecker | 10 | slope and drainage grade checks, mulch depth and soil pH verdicts, irrigation water, sprinkler heads, plant... |
| landscapingconverter | 10 | Landscaping converter helpers for area, mulch, soil, gravel, sod, planting, fencing, irrigation, and slope ... |
| landscapingestimator | 10 | mulch, sod, seed, fertilizer, gravel, pavers, retaining walls, irrigation, and mowing time |
| landscapingplanner | 10 | Landscaping planner helpers for mulch, sod, stone, pavers, irrigation, planting, walls, seed, fertilizer, a... |
| landscapingscheduler | 10 | crew hours, route capacity, visit frequency, backlog recovery, and route economics |
| landscapingtracker | 10 | Landscaping tracker helpers for mulch, seed, fertilizer, irrigation, sod, planting, gravel, mowing time, an... |
| languages | 9 | name, script, rough speakers rank, greeting, family and Indian-language check for 11 la... |
| lasers | 8 | photon, beam, pulse and irradiance helpers for laser work |
| laundryanalyzer | 9 | detergent dosing, water and energy use, wash cost, spin moisture, drying time, drum fill, soaking and wash ... |
| laundrycalc | 10 | water, detergent, energy, cost, loads, drying time, moisture, bleach and softener dosing, and wash temperat... |
| laundrychecker | 10 | detergent dose, water and energy use, cost per load, load fill, safe capacity, air-drying time, stain soaki... |
| laundryconverter | 10 | load weight, wash temperature, detergent, water, fabric weight, and machine capacity conversions |
| laundryestimator | 10 | Laundry estimator helpers for load sizing, water, detergent, drying, energy, cost and turnaround estimates |
| laundryplanner | 10 | loads, detergent and water use, cycle time, drying, energy and cost estimates |
| laundryscheduler | 10 | load counts, cycle timing, water, detergent, energy, cost, drying time, and deadline planning |
| laundrytracker | 10 | Laundry tracker helpers for loads, water, detergent, cost, energy, drying time, and progress |
| lighting | 8 | lux, lumens, fixtures, efficacy and running-cost helpers |
| literature | 8 | reading time, book length, readability, sentence and syllable counting, haiku check |
| llmactivation | 10 | activation helpers values x1000 |
| llmalignment | 10 | alignment and preference tuning |
| llmattention | 10 | attention mechanism math |
| llmbatching | 10 | batch sizing and padding |
| llmchattemplate | 10 | chat template token accounting |
| llmcheckpoint | 10 | checkpoint size and rotation |
| llmcompression | 10 | model compression estimates |
| llmcontext | 10 | context window accounting |
| llmcputraining | 10 | cpu training estimates |
| llmdatacleaning | 10 | data cleaning quality |
| llmdataloader | 10 | dataloader throughput |
| llmdataset | 10 | dataset splits and tokens |
| llmdedup | 10 | deduplication estimates |
| llmdistillation | 10 | teacher student distillation |
| llmembedding | 10 | embedding table math |
| llmevaluation | 10 | benchmark evaluation metrics |
| llmexport | 10 | model export formats |
| llmfinetuning | 10 | fine tuning and lora |
| llmgradcheckpoint | 10 | gradient checkpointing |
| llmgradient | 10 | gradient math |
| llminference | 10 | inference latency throughput |
| llminitialization | 10 | weight initialization |
| llmkvcache | 10 | kv cache sizing |
| llmlora | 10 | lora adapters |
| llmloss | 10 | loss functions scaled |
| llmmemory | 10 | gpu memory estimates |
| llmmixedprecision | 10 | mixed precision training |
| llmmoe | 10 | mixture of experts |
| llmnormalization | 10 | normalization layers |
| llmoneclick | 10 | one click llm setup |
| llmoptimizer | 10 | optimizers adam sgd |
| llmparallelism | 10 | parallel training |
| llmperplexity | 10 | perplexity from loss |
| llmpositional | 10 | positional encoding |
| llmprompt | 10 | prompt engineering tokens |
| llmpruning | 10 | pruning sparsity |
| llmquantization | 10 | quantization bits |
| llmrag | 10 | retrieval augmented generation |
| llmregularization | 10 | regularization methods |
| llmrope | 10 | rotary position embeddings |
| llmsafetyfilter | 10 | safety filtering |
| llmsampling | 10 | decoding sampling |
| llmscheduler | 10 | request scheduling |
| llmserving | 10 | llm serving capacity |
| llmsharding | 10 | model sharding |
| llmstreaming | 10 | streaming generation |
| llmtokenizer | 10 | bpe tokenizer math |
| llmtraining | 10 | training run estimates |
| llmtransformer | 10 | transformer architecture |
| llmvocab | 10 | vocabulary coverage |
| logistics | 8 | shipping weight, cost, delivery time, fuel, pallets, warehouse and reorder helpers |
| logisticsanalyzer | 10 | EOQ, reorder point, safety stock, inventory cost, fill rate, transport cost, cube use, tonne-km, on-time ra... |
| logisticscalc | 10 | Logistics calculation helpers for volumetric weight, freight cost, delivery time, fuel, warehouse use and r... |
| logisticschecker | 10 | Logistics checker helpers for volumetric weight, packing counts, service rates, load use, stock cover, and ... |
| logisticsconverter | 10 | weight and volume conversions, volumetric and chargeable weight, pallet counts, freight cost, fuel, and NMF... |
| logisticsestimator | 10 | volumetric and chargeable weight, freight and landed cost, fuel surcharge, pallets, trucks, warehouse space... |
| logisticsplanner | 10 | order quantities, reorder points, safety stock, inventory cost, truck loads, warehouse use, delivery time, ... |
| logisticsscheduler | 10 | travel time, delivery windows, vehicle capacity, loading dock scheduling, and route timing estimates |
| logisticstracker | 10 | ETA, route progress, speed, fuel, cost, volumetric weight, delays and on-time performance |
| logs | 9 | format, filter and parse log lines by severity level |
| machining | 8 | speeds, feeds, power, tap drill and tool-life helpers |
| mailtools | 10 | parse, clean, mask and check email addresses and subjects |
| marineanalyzer | 10 | seawater density, pressure, sound speed, dissolved oxygen, chlorinity, freezing point, buoyancy, wave power... |
| marinecalc | 10 | displacement, hull speed, voyage time, fuel, conversions, propeller slip, anchor chain, draft change, tide ... |
| marinechecker | 10 | hull speed, displacement, buoyancy, propeller slip, fuel range, anchor scope and stability estimates for bo... |
| marineconverter | 10 | knots, nautical miles, fathoms, draft depth, voyage time and fuel estimates |
| marineestimator | 10 | displacement, deadweight, Admiralty power, TPC, wetted surface, Froude number, fuel, paint and hull form class |
| marineplanner | 10 | speed conversions, passage time, fuel, range, under-keel clearance, and berth planning |
| marinescheduler | 10 | voyage time, speed to arrive on time, ETA buffer, fuel use and cost, port turnaround, cargo loading, berth ... |
| marinetracker | 10 | waypoint distance, speed over ground, ETA, fuel range, closest point of approach, anchor scope, tide height... |
| markdown | 9 | make Markdown, and a small Markdown-to-HTML |
| marketinganalyzer | 10 | funnel rates, CAC/LTV, ROAS, break-even, and budget estimates |
| marketingcalc | 9 | CTR, CPC, CPM, conversion rate, ROAS, ROI, CAC, LTV, and break-even units |
| marketingchecker | 10 | CTR, CPC, CPA, conversion rate, ROAS, break-even ROAS, email open rate, impressions needed, campaign health... |
| marketingconverter | 10 | ad cost, click, conversion, and return metrics |
| marketingestimator | 10 | ad cost, click, conversion, ROAS and break-even estimates for campaigns |
| marketingplanner | 10 | CPM, CPC, CTR, ROAS, reach, frequency, budget pacing and channel split estimates |
| marketingscheduler | 10 | posting intervals, campaign volume, engagement, reach decay, slot scoring and frequency checks |
| marketingtracker | 10 | CTR, CPC, CPM, conversion rate, CPA, ROAS, ROI, revenue per click, projected conversions and a ROAS label |
| marketplace | 7 | commission, seller payout, buyer total, ratings, stock and shipping helpers |
| masonry | 8 | brick/block wall area, brick counts, mortar, cement and weight estimates (all lengths in metres) |
| materials | 8 | density, stress, strain and heat helpers for common materials calculations |
| materialsanalyzer | 10 | stress, strain, modulus, hardness, thermal, electrical and fracture estimates |
| materialscalc | 10 | Materials calculation helpers for concrete, cement, bricks, paint, tiles, steel, plaster, sand, aggregate a... |
| materialschecker | 10 | stress, strain, modulus, hardness, density, thermal expansion and strength checks |
| materialsconverter | 10 | density, sheet/bar/pipe weights, stress, thermal expansion, hardness-based strength and elongation estimates |
| materialsestimator | 10 | Materials estimator helpers for concrete, paint, tiles, bricks, drywall, gravel, lumber, rebar, roofing and... |
| materialsplanner | 10 | MRP netting, safety stock, reorder point, EOQ, lot sizing and stock cover estimates |
| materialsscheduler | 9 | MRP net requirements, reorder points, safety stock, EOQ, lot sizing, and delivery scheduling |
| materialstracker | 10 | concrete mix quantities, bricks, paint, steel weight, tiles, plywood, reorder point and wastage |
| math | 10 | extra maths helpers |
| matrix | 10 | 2x2 and 3x3 matrix maths (entries given row by row; text results use "a,b;c,d") |
| mechanicalanalyzer | 10 | torque, shaft and bending stress, safety factor, vibration, deflection, gears, bearing life, thermal expans... |
| mechanicalcalc | 10 | torque, shaft power, gears, belts, springs, pressure vessels, beam deflection, torsion and hydraulics (SI u... |
| mechanicalchecker | 10 | stress, strain, deflection, buckling and safety-factor estimates for quick engineering checks |
| mechanicalconverter | 10 | torque, power, gear ratio, belt speed, stress, strain, pressure, and unit conversions |
| mechanicalestimator | 10 | material, machining, labor, paint, weld and total cost estimates |
| mechanicalplanner | 10 | torque, gears, belts, cylinders, springs, shafts, beams, screws and cutting speed |
| mechanicalscheduler | 10 | takt time, utilization, OEE, MTBF/MTTR, throughput, shift capacity, lead time, required machine hours and b... |
| mechanicaltracker | 10 | Mechanical tracker helpers for gearing, torque, slew motion, backlash, solar hour angle, and wind load esti... |
| meditation | 8 | breathing patterns, session timing, and practice progress helpers |
| metallurgy | 8 | metal density, melting points, hardness, strength and alloy helpers |
| meteorologyanalyzer | 10 | dew point, humidity, heat index, wind chill, cloud base, pressure and density altitude, potential temperatu... |
| meteorologycalc | 10 | dew point, humidity, wind chill, heat index, pressure altitude, cloud base and related weather formulas |
| meteorologychecker | 10 | dew point, heat index, wind chill, humidity, pressure altitude, cloud base, rain and wind classification |
| meteorologyconverter | 10 | temperature, wind speed, pressure and rainfall unit conversions plus dew point and wind chill estimates |
| meteorologyestimator | 10 | dew point, heat index, wind chill, humidity, air density, pressure, cloud base, Beaufort scale and potentia... |
| meteorologyplanner | 9 | dew point, wind chill, cloud base, rainfall, storm distance, Beaufort scale and pressure trend for weather ... |
| meteorologyscheduler | 10 | observation interval, daylight, degree-days, alert timing, and data completeness estimates |
| meteorologytracker | 10 | wind chill, heat index, dew point, humidity, pressure altitude, sea-level pressure, cloud base, Beaufort sc... |
| metros | 8 | metro rail journey time, frequency, capacity and fare helpers |
| microbiologyanalyzer | 10 | Microbiology analyzer helpers for CFU counts, cell density, viability, optical density, serial dilutions, i... |
| microbiologycalc | 10 | CFU and plaque counts, OD600, hemocytometer, growth, MOI, dilutions and inhibition |
| microbiologychecker | 10 | CFU counts, dilutions, growth, OD600 and zone checks |
| microbiologyconverter | 10 | dilutions, CFU counts, OD, inoculum, growth and media estimates |
| microbiologyestimator | 10 | CFU counts, hemocytometer and OD600 cell density, growth projection, dilution, viability and agar plate est... |
| microbiologyplanner | 10 | Microbiology planner helpers for inoculum, dilution, CFU counts, growth, agar, media, plates, and incubator... |
| microbiologyscheduler | 10 | Microbiology scheduler helpers for incubation timing, incubator capacity, autoclave and media batches, staf... |
| microbiologytracker | 10 | CFU counts, cell density, dilutions, viability and colony growth |
| mininganalyzer | 9 | strip ratio, cutoff grade, contained metal, recovery, dilution, dry tonnes, Bond grinding energy, and reser... |
| miningcalc | 10 | ore tonnes, contained metal, strip ratio, cutoff grade, throughput, mine life, dilution, powder factor, tru... |
| miningchecker | 10 | ore grade, recovery, strip ratio, cut-off grade, dilution, tonnage and assay checks for mine planning |
| miningconverter | 10 | Mining converter helpers for ore grade, tonnage, volume, contained metal, recovery, and moisture corrections |
| miningestimator | 10 | ore tonnage, metal content, strip ratio, cutoff grade, recovery, dilution, mine life, revenue, loose volume... |
| miningplanner | 10 | ore tonnage, strip ratio, recovered metal, cut-off grade, mine life, benches, haul cycles, truck trips, dil... |
| miningscheduler | 10 | daily ore output, truck fleet sizing, haul cycle time, trips per shift, stripping ratio, block duration, fl... |
| miningtracker | 10 | mining tracker helpers for hashrate share, block rewards, power cost, pool fees, profitability, efficiency,... |
| money | 6 | Indian number format, rupees, lakh/crore, GST |
| motion | 9 | easing, animation interpolation and basic kinematics helpers |
| mountains | 8 | altitude, pressure, temperature, slope and hiking helpers |
| movies | 8 | runtime text, box office multiple, rating names, sequel gaps, watch time, ticket revenu... |
| music | 10 | notes, scales, chords, intervals and tempo helpers |
| navigation | 8 | headings, compass points, turn guidance, ETA and dead reckoning |
| networking | 8 | download time from MB/Mbps, ping quality, subnet hosts from prefix, bandwidth share, la... |
| neurologyanalyzer | 10 | GCS and NIHSS scoring, cerebral perfusion, nerve conduction, EEG alpha ratio, MMSE, stroke growth and pupil... |
| neurologycalc | 10 | coma and stroke scores, cerebral perfusion, hemorrhage volume, nerve conduction, phenytoin correction, osmo... |
| neurologychecker | 10 | GCS and NIHSS scoring, ICH volume, cerebral perfusion pressure, nerve conduction, EEG bands, MMSE and ABCD2... |
| neurologyconverter | 10 | nerve conduction, EEG frequency, CSF pressure, cerebral perfusion, glucose ratio, and corrected phenytoin e... |
| neurologyestimator | 10 | perfusion pressures, hematoma volume, stroke and coma scales, and common lab corrections |
| neurologyplanner | 10 | Neurology planner helpers for clinic capacity, follow-up timing, symptom diaries, medication supply, and as... |
| neurologyscheduler | 10 | appointment length, wait estimates, slot use, overbooking, EEG sessions, clinic capacity, urgent reserves, ... |
| neurologytracker | 10 | relapse and seizure rates, headache and MIDAS scoring, GCS and MMSE assessment, nerve conduction, tremor ti... |
| notes | 9 | helpers for plain-text notes, titles, previews and #tags |
| notifications | 9 | open rate percent, quiet hours check (hour in range, wraps past midnight; start inclusi... |
| numbers | 10 | formatting, digits, ordinals, roman numerals and safe parsing |
| nursinganalyzer | 10 | IV rates, drug dosing, MAP, BSA, BMI, urine output, and Apgar scoring |
| nursingcalc | 10 | Nursing calculation helpers for IV infusions, medication doses, fluids, BMI, BSA, MAP, and urine output |
| nursingchecker | 10 | IV drip and infusion rates, weight-based dosing, vital-sign and body-size checks |
| nursingconverter | 10 | drug dose units, patient weight, temperature, fluid volume, dose volume, and IV drip rate conversions |
| nursingestimator | 10 | IV drip and infusion rates, weight-based dosing, body surface area, maintenance fluids, urine output, and m... |
| nursingplanner | 10 | Nursing planner helpers for staffing ratios, required nurses, nursing hours per patient day, coverage, work... |
| nursingscheduler | 10 | nurse-patient ratios, FTE and staffing needs, shift coverage, overtime, rest, handover time, and premium pay |
| nursingtracker | 10 | nursing/breastfeeding session tracking helpers for feeds, output, intake and growth checks |
| nutrition | 9 | BMI, calories, macros, BMR, water and daily nutrient needs |
| oceanography | 8 | seawater, waves, pressure, tides zones and wind helpers |
| oncologyanalyzer | 10 | BSA, tumor volume, chemotherapy and radiation dose estimates, ANC, and RECIST response |
| oncologycalc | 10 | body surface area, chemotherapy dosing, blood counts, tumor size and PSA change estimates |
| oncologychecker | 10 | tumor volume and RECIST change, response category, BSA and chemotherapy dosing, ANC, Ki-67 index, dose inte... |
| oncologyconverter | 10 | BSA, renal and chemotherapy dosing, corrected calcium, ANC, tumor volume, RECIST change, and radiation BED ... |
| oncologyestimator | 10 | body surface area, chemotherapy dosing, blood counts, tumor size, and radiation dose equivalence |
| oncologyplanner | 10 | body surface area, chemotherapy dosing, blood counts, radiotherapy dose and tumor volume estimates |
| oncologyscheduler | 10 | Oncology scheduler helpers for chemotherapy cycles, infusion chair capacity, radiation fractions, adherence... |
| oncologytracker | 10 | BSA, renal dosing, tumor measurements, dose intensity, ANC and radiotherapy BED/EQD2 estimates |
| ophthalmologyanalyzer | 10 | refraction, keratometry, IOL power, IOP correction, perfusion pressure, accommodation and acuity conversion |
| ophthalmologycalc | 10 | refraction, keratometry, IOL power, prism, perfusion pressure and accommodation estimates |
| ophthalmologychecker | 10 | refraction, keratometry, IOL power, IOP correction, vertex conversion, acuity and classification estimates |
| ophthalmologyconverter | 10 | lens power, vertex distance, keratometry, IOL power and visual acuity conversions |
| ophthalmologyestimator | 10 | refraction, keratometry, IOL power, visual acuity, accommodation and IOP correction estimates |
| ophthalmologyplanner | 10 | refraction, keratometry, IOL power, IOP correction, acuity, prism, clinic slots and follow-up timing |
| ophthalmologyscheduler | 9 | Ophthalmology scheduler helpers for clinic slots, dilation waits, surgery blocks, follow-ups, overbooking, ... |
| ophthalmologytracker | 10 | refraction, keratometry, IOL power, IOP correction, visual acuity, cup-disc and RNFL change estimates |
| optics | 10 | lenses, refraction, apertures and light travel helpers |
| orthopedicsanalyzer | 10 | bone density T-score and class, joint loads, range of motion, leg length discrepancy, disability score, Cob... |
| orthopedicscalc | 10 | knee joint load, bone density T-score, range-of-motion deficit, joint torque, compartment pressure, tractio... |
| orthopedicschecker | 10 | joint load and stress, bone-density T-score, Cobb angle severity, Oswestry disability, patellar and spinal ... |
| orthopedicsconverter | 10 | length, weight, torque, joint range of motion, leg length discrepancy and bone density T-score conversions |
| orthopedicsestimator | 10 | joint load, bone density, disability scores, traction, tourniquet and compartment pressure estimates |
| orthopedicsplanner | 10 | knee joint load, bone density T-score, cartilage contact pressure, joint torque, range-of-motion deficit, c... |
| orthopedicsscheduler | 10 | operating-room block capacity for joint and trauma cases, block utilisation and overrun, waitlist clearance... |
| orthopedicstracker | 10 | BMI, knee and hip joint load, range of motion, pain and rehab progress, bone density category, leg length d... |
| otp | 10 | one-time password codes, checking, masking and expiry |
| packaging | 8 | box volume, surface area, dimensional/billable weight, fit checks and packing counts |
| panchang | 10 | Indian calendar helpers (tithi 1-30, masa 1-12, nakshatra 1-27, vara 1=Ravivaar/Sunday... |
| parentinganalyzer | 10 | age-based sleep, screen time, nutrition, homework, bedtime and praise-ratio estimates for children and teens |
| parentingcalc | 10 | infant feeding amounts, child BMI, predicted adult height, sleep and screen-time guides, age in months, for... |
| parentingchecker | 10 | child BMI, predicted height, sleep and screen limits, water, weight-based dose cap, fever status, bedtime, ... |
| parentingconverter | 10 | child age, weight, height, temperature, feeding, pregnancy, BMI, diaper and shoe size conversions |
| parentingestimator | 10 | childcare and supply costs, sleep and nap needs, feeding amounts, clothing size, savings, ratios, and scree... |
| parentingplanner | 10 | infant milk and feeding estimates, sleep and screen-time guidance by age, diaper and childcare budgeting, c... |
| parentingscheduler | 10 | sleep windows, feeding intervals, custody splits, handovers, pickup timing, activity and routine tracking |
| parentingtracker | 10 | child BMI, growth velocity, milk feeds, sleep and screen-time guidance, mid-parental height, fever status a... |
| parking | 8 | parking fees, duration, occupancy and pass savings |
| particleanalyzer | 10 | size distribution span, surface area, Stokes settling, diffusion, concentration and Reynolds number |
| particlecalc | 10 | relativistic momentum, beta/gamma, de Broglie wavelength, decay, and magnetic bending (energies in GeV, mom... |
| particlechecker | 10 | momentum, energy, relativistic, wavelength and decay checks for a particle |
| particleconverter | 10 | size unit and mesh conversion, sphere volume and surface, particle mass and count, specific surface area, S... |
| particleestimator | 10 | relativistic momentum, energy, de Broglie wavelength, decay length, survival, and particle-count estimates |
| particleplanner | 10 | emission rates, lifetimes, pool sizing, budgets, and fade/size curves for particle systems |
| particlescheduler | 10 | emission timing, steady-state alive count, pool sizing, per-frame spawn counts, bursts, and budget limits f... |
| particletracker | 10 | spatial and momentum resolution, sagitta, multiple scattering, drift distance, efficiency and occupancy est... |
| passportanalyzer | 10 | MRZ check digits, expiry, validity, pages, photo compliance and renewal estimates |
| passportcalc | 10 | passport validity, renewal, fee, booklet-page, photo-pixel and MRZ check-digit helpers |
| passportchecker | 10 | expiry and six-month-rule checks, validity windows, blank-page estimates, photo size ratio, and fee-per-yea... |
| passportconverter | 10 | photo size, DPI/pixels, head ratio, file size and validity conversions for passport applications |
| passportestimator | 10 | fees, validity, remaining pages, trips, processing time, and renewal urgency |
| passportplanner | 10 | validity, expiry, pages, fees, processing times, renewal windows and travel document readiness estimates |
| passportscheduler | 10 | slot capacity, wait times, utilization, no-show overbooking, processing timelines, fees and renewal eligibi... |
| passporttracker | 10 | expiry countdowns, six-month-rule checks, application progress, processing estimates, blank pages and renew... |
| passwords | 10 | password strength, generation, masking and policy checks |
| paths | 7 | split and join file paths as text |
| patterns | 9 | simple text patterns (* ? [a-z] [!0-9] \escape) |
| payroll | 9 | salary, wages, overtime, tax and net pay helpers |
| pediatricsanalyzer | 10 | weight-based dosing, Holliday-Segar fluids, BSA, growth estimates and tube sizing |
| pediatricscalc | 10 | weight-based dosing, Holliday-Segar fluids, BMI, BSA, estimated weight, blood pressure, urine output and bo... |
| pediatricschecker | 10 | weight-based dosing, Holliday-Segar fluids, BSA, BMI, airway sizing, defibrillation, dehydration and correc... |
| pediatricsconverter | 10 | weight, height, temperature, dosing, fluids, BMI and BSA estimates for children |
| pediatricsestimator | 10 | weight-based dosing, Clark and Young rules, BSA, Holliday-Segar fluids, BMI, APLS weight, tube size, blood ... |
| pediatricsplanner | 10 | expected weight, Holliday-Segar maintenance fluids, BSA, BMI, weight-based dosing, fluid bolus, ETT size an... |
| pediatricsscheduler | 10 | well-child visit timing, clinic slots, wait estimates, utilization, overbooking, follow-up and age grouping |
| pediatricstracker | 10 | BMI, expected growth, weight-based dosing, Holliday-Segar fluids, BSA, fever and dehydration estimates |
| petcareanalyzer | 10 | resting and daily energy needs, ideal weight from body condition score, food and water amounts, human-equiv... |
| petcarecalc | 10 | pet care estimates - resting/daily energy needs, food and water amounts, human-equivalent age, ideal weight... |
| petcarechecker | 10 | feeding calories, water, meds, weight, age and safety estimates for dogs and cats |
| petcareconverter | 10 | weight, age, food, water, dose and temperature conversions for dogs and cats |
| petcareestimator | 10 | food, calories, water, age, litter, boarding and vet budgets |
| petcareplanner | 10 | dog and cat calorie needs (70 x kg^0.75 resting energy x activity factor), food portions, water intake, hum... |
| petcarescheduler | 10 | Pet care scheduler helpers for feeding, walks, medication, grooming, boarding, hydration and vaccine timing |
| petcaretracker | 10 | daily calories, food and water amounts, medication dose, weight change, dog age in human years, vaccination... |
| petroleumanalyzer | 10 | API gravity, Watson K factor, diesel index, octane AKI, sulfur, boiling point and volume correction estimates |
| petroleumcalc | 9 | Petroleum calculation helpers for API gravity, volume conversion, drilling pressures, reservoir volumes, Da... |
| petroleumchecker | 10 | API gravity, specific gravity, volume and mass conversions, water cut, sulfur, and crude classification checks |
| petroleumconverter | 10 | API gravity, specific gravity, density, barrels, liters, gallons, cubic meters, mass and temperature-correc... |
| petroleumestimator | 10 | tank volumes, stockpile and reserves estimates, drilling costs, production decline, pipeline flow, and fuel... |
| petroleumplanner | 10 | API gravity, pressure, reserves, decline, water cut and pipeline volume estimates |
| petroleumscheduler | 10 | Petroleum scheduler helpers for pump runs, tank ullage, inventory cover, pipeline batches, stock forecasts ... |
| petroleumtracker | 10 | barrel conversions, API gravity, tank and pipeline volumes, stock cover, pricing and emissions estimates |
| pets | 12 | dog and cat human-year estimates, food, water, vet visits, weight class, exercise and s... |
| pharmacy | 8 | dosage, supply and infusion calculations |
| pharmacyanalyzer | 10 | weight-based dosing, dilution, IV drip rate, creatinine clearance, body surface area, supply, adherence, re... |
| pharmacycalc | 10 | weight-based dosing, tablet and liquid quantities, IV infusion rates, creatinine clearance, body surface ar... |
| pharmacychecker | 10 | days supply, dosing, renal function, body size, infusion rates and adherence |
| pharmacyconverter | 10 | mass, strength, milliequivalent, molar, dilution and drip-rate conversions |
| pharmacyestimator | 9 | dose volumes, tablet counts, dilution, infusion rates, refills and stock days |
| pharmacyplanner | 10 | Pharmacy planner helpers for days supply, refills, adherence, stock levels, expiry waste, and medicine costs |
| pharmacyscheduler | 10 | days supply, refill timing, dose intervals, adherence, queue wait, shift coverage and stock planning |
| pharmacytracker | 10 | Pharmacy tracker helpers for days supply, adherence, refills, stock cover, expiry risk, and daily medicatio... |
| phonetics | 7 | Soundex codes, syllable and sound counts, rhyme keys, NATO spelling |
| photography | 8 | aperture stops, shutter speed and ISO noise names, exposure value, megapixels, print si... |
| physics | 10 | speed, force, energy, momentum and other everyday physics |
| physiotherapyanalyzer | 10 | walk-test prediction, symmetry, ROM, disability, strength, exercise HR, gait and fall-risk scores |
| physiotherapycalc | 10 | range of motion, rehab load, heart-rate targets, walk-test prediction, pain, gait and joint torque estimates |
| physiotherapychecker | 10 | range of motion, pain and disability scores, balance, mobility, strength symmetry and exercise targets |
| physiotherapyconverter | 10 | load, range of motion, heart rate, gait speed, energy, ultrasound dose and torque estimates |
| physiotherapyestimator | 10 | range of motion, strength symmetry, walk test, gait, strength and session estimates |
| physiotherapyplanner | 10 | strength estimates, training load, heart-rate targets, recovery progress and session planning |
| physiotherapyscheduler | 10 | session slots, program totals, costs, utilisation, adherence and waitlist estimates |
| physiotherapytracker | 10 | range-of-motion deficit and progress, pain change, adherence, exercise volume, load progression, walk speed... |
| plants | 8 | watering timing by soil moisture, sunlight names, growth rate, pot size-up, leaf health... |
| plumbing | 18 | approximate pipe flow, tank volume, pressure head, pipe length with wastage, tap drip w... |
| pneumatics | 8 | air cylinder force, volume, consumption and pressure helpers |
| podcast | 8 | episode file size, playback time at speed, chapters, download time, loudness and season... |
| poetry | 8 | syllable, rhyme, line, stanza, haiku and acrostic helpers for verse |
| privacy | 8 | masking, redaction and password-strength helpers |
| probability | 10 | chances, odds, combinations and binomial probability |
| procurementanalyzer | 10 | total cost, savings, EOQ, reorder point, safety stock, supplier score and delivery quality |
| procurementcalc | 10 | order costs, landed cost, EOQ, reorder point, safety stock, savings and supplier scoring |
| procurementchecker | 10 | landed cost, discounts, budget use, EOQ, reorder point, safety stock, supplier score and price variance checks |
| procurementconverter | 10 | landed cost, tax, currency, unit-of-measure, pack rounding, payment terms, EOQ and savings |
| procurementestimator | 10 | landed cost, EOQ, reorder point, safety stock, bulk discount, total cost of ownership, price variance, shou... |
| procurementplanner | 10 | EOQ, reorder point, safety stock, annual cost, supply cover, pack rounding, budget variance, and supplier s... |
| procurementscheduler | 10 | reorder points, order quantities, safety stock, lead-time demand, costs, and supplier scoring |
| procurementtracker | 10 | purchase order costs, savings, supplier performance, reorder points and budget tracking |
| property | 10 | home price, loan, rent and area helpers |
| psychiatryanalyzer | 10 | PHQ-9 and GAD-7 severity, score change, PANSS reduction, treatment response and remission, Bazett QTc, slee... |
| psychiatrycalc | 10 | PHQ-9 and GAD-7 severity bands, symptom response, antipsychotic and benzodiazepine dose equivalents, clozap... |
| psychiatrychecker | 10 | PHQ-9 and GAD-7 severity bands, treatment response and remission checks, symptom-score change, sleep effici... |
| psychiatryconverter | 10 | approximate dose-equivalence conversions for antipsychotics (chlorpromazine equivalents), benzodiazepines (... |
| psychiatryestimator | 10 | PHQ-9/GAD-7 severity bands, symptom change, QTc, creatinine clearance, screening PPV, NNT, adherence and me... |
| psychiatryplanner | 10 | Psychiatry planner helpers for PHQ-9 and GAD-7 scoring, medication adherence and supply, clinic capacity, s... |
| psychiatryscheduler | 10 | clinic slot capacity, utilisation, no-show overbooking, wait times, follow-up intervals, session length, an... |
| psychiatrytracker | 10 | PHQ-9 and GAD-7 scoring, severity bands, treatment response, remission, medication adherence, and reliable ... |
| psychologyanalyzer | 10 | IQ z-scores and percentiles, reliability, effect sizes, correlation tests and PHQ-9 severity bands |
| psychologycalc | 10 | z-scores, effect sizes, reliability, measurement error and sample size estimates |
| psychologychecker | 10 | reliability, measurement error, standard scores, effect sizes and score interpretation estimates |
| psychologyconverter | 10 | IQ, z, T and scaled scores, percentile, stanine, SEM, mental age and Cohen d |
| psychologyestimator | 10 | z/IQ/T scores, Cohen's d, reliability, SEM, reliable change and corrected correlation |
| psychologyplanner | 10 | PHQ-9 and GAD-7 severity bands, WHO-5 well-being percent, session adherence, reliable change index, memory ... |
| psychologyscheduler | 10 | session capacity, waitlist, booking lead time, no-show risk, utilization, fees, caseload and follow-up inte... |
| psychologytracker | 10 | PHQ-9 and GAD-7 scoring, mood and sleep tracking, effect size and reliable change |
| quantumanalyzer | 10 | state space size, measurement statistics, fidelity, decoherence, readout correction and photon relations |
| quantumcalc | 10 | photon energy, de Broglie wavelength, hydrogen levels, particle-in-a-box, tunnelling, uncertainty, oscillat... |
| quantumchecker | 10 | state norm, probability, fidelity, shot noise, decoherence, CHSH and Grover estimates |
| quantumconverter | 10 | photon energy, wavelength, frequency, flux, de Broglie wavelength, detector responsivity/EQE, Grover iterat... |
| quantumestimator | 10 | shot counts, standard errors, confidence widths, Pauli variance, amplitude and phase estimation costs, Hami... |
| quantumplanner | 10 | simulation memory, circuit success, shot counts, Grover/QFT sizing, coherence budgets, and surface-code est... |
| quantumscheduler | 9 | shot counts, runtime and queue estimates, circuit success probability, surface-code qubit overhead, idle de... |
| quantumtracker | 10 | photon energy, de Broglie wavelength, Heisenberg uncertainty, Bohr levels, tunnelling and wavepacket spread... |
| quiz | 10 | scores, grades, pass checks and answer helpers for quizzes |
| radiologyanalyzer | 10 | CT dose estimates, Hounsfield units, image quality metrics, magnification, attenuation and lesion measurements |
| radiologycalc | 10 | magnification, geometric unsharpness, inverse-square law, mAs, CT pitch and dose estimates, Hounsfield unit... |
| radiologychecker | 10 | CT dose indices, magnification, inverse-square and HVL attenuation, geometric unsharpness, pixel size and c... |
| radiologyconverter | 10 | dose, activity, decay, CT and image-window conversions |
| radiologyestimator | 10 | Radiology estimator helpers for dose, attenuation, decay, magnification, unsharpness, contrast volume and e... |
| radiologyplanner | 10 | Radiology planner helpers for exam scheduling, scanner capacity, contrast volume, magnification, and dose e... |
| radiologyscheduler | 10 | scanner utilization, exam throughput, block time, wait and backlog estimates, idle time, no-show overbookin... |
| radiologytracker | 10 | CT dose indices, effective dose, contrast volume, tracer decay, cumulative dose limits and report backlog e... |
| rail | 9 | train travel time, fares, berths, delays and PNR checks |
| railway | 9 | train average speed, journey time and distance, Indian sleeper berth type from seat num... |
| random | 5 | games and chance helpers |
| recycling | 8 | recycling rates, savings estimates and scrap value |
| relativityanalyzer | 10 | beta, Lorentz factor, time dilation, length contraction, relativistic momentum and energy, velocity additio... |
| relativitycalc | 10 | Lorentz factor, time dilation, length contraction, relativistic momentum and energy, velocity addition, Dop... |
| relativitychecker | 10 | Lorentz factor, time dilation, length contraction, relativistic energy, momentum, velocity addition and Dop... |
| relativityconverter | 10 | beta, Lorentz factor, time dilation, length contraction, energy, momentum, Doppler shift, and velocity addi... |
| relativityestimator | 10 | beta, Lorentz factor, time dilation, length contraction, relativistic momentum and energy, velocity additio... |
| relativityplanner | 10 | Lorentz factor, time dilation, length contraction, velocity addition, Doppler shift, energy, momentum, Schw... |
| relativityscheduler | 10 | Relativity scheduler helpers for Lorentz factors, proper time, light delay, simultaneity, Doppler clock rat... |
| relativitytracker | 10 | Lorentz factor, time dilation, length contraction, relativistic momentum and energy, velocity addition, Dop... |
| renovationanalyzer | 10 | paint, flooring, tiles, drywall, budget, contingency, ROI and schedule estimates |
| renovationcalc | 10 | paint, tiles, flooring, concrete, plaster, drywall, skirting, cost and labour estimates |
| renovationchecker | 10 | Renovation checker helpers for tiles, paint, wallpaper, plaster, skirting, material waste, labour days, con... |
| renovationconverter | 10 | Renovation converter helpers for wall area, paint, tiles, wallpaper, flooring, bricks, concrete, plaster, s... |
| renovationestimator | 9 | paint, flooring, tiles, drywall, concrete, costs, and labor estimates |
| renovationplanner | 10 | Renovation planner helpers for paint, flooring, drywall, concrete, skirting, adhesive, labour days, and ren... |
| renovationscheduler | 9 | task duration, crew sizing, sequencing, float, material lead times, progress and delay cost estimates |
| renovationtracker | 10 | Renovation tracker helpers for budget, materials, labour, timelines and progress tracking |
| rentals | 8 | rent, deposit, late-fee and rental-yield helpers |
| retailanalyzer | 10 | retail sales, margin, inventory and shrinkage analysis helpers |
| retailcalc | 10 | markup, margin, discounts, sales per area, sell-through, inventory turnover, conversion, basket, shrinkage,... |
| retailchecker | 10 | discounts, final prices, unit prices, margins, BOGO offers, charm pricing, bulk tiers, and stock status for... |
| retailconverter | 10 | discount, markup, margin, tax, unit price, conversion rate, average order value, break-even units, and inve... |
| retailestimator | 10 | Retail estimator helpers for margins, inventory, sell-through, break-even, and store performance |
| retailplanner | 10 | sales density, GMROI, sell-through, weeks of supply, open-to-buy, turnover, markdown, shrink, facings and s... |
| retailscheduler | 10 | Retail scheduler helpers for staffing levels, shift coverage, breaks, overtime and labor cost estimates |
| retailtracker | 10 | conversion, basket value, sell-through, inventory turnover, shrinkage and footfall forecasts for store perf... |
| retry | 7 | backoff timing and simple rate limiting |
| rivers | 8 | river flow, discharge and channel hydraulics helpers |
| roads | 8 | travel time, fuel, braking, stopping, grade and paving helpers |
| robotics | 15 | wheel rpm from speed and diameter, gear output rpm and torque, servo angle clamp and na... |
| roboticsanalyzer | 10 | joint torque, gearing, motor and wheel speed, encoder resolution, reach, power, and battery runtime estimates |
| roboticscalc | 10 | wheel speed, differential drive, gears, encoders, torque, stopping distance and battery runtime |
| roboticschecker | 10 | payload safety factor, torque margin, reach use, repeatability, encoder resolution, gear ratio, cycle time,... |
| roboticsconverter | 10 | speed, angle, gear, wheel, encoder, motor power and servo conversions |
| roboticsestimator | 10 | encoder odometry, differential-drive heading, scalar Kalman and complementary filtering, inverse-variance s... |
| roboticsplanner | 10 | reach, inverse kinematics, joint timing, trajectory and grid planning estimates |
| roboticsscheduler | 9 | task utilization, rate-monotonic bounds, response time, slack, tick timing and overload estimates |
| roboticstracker | 10 | Robotics tracker helpers for encoder conversion, wheel speed, differential-drive odometry, PID control, pos... |
| salesanalyzer | 10 | conversion, win rate, deal size, quota, pipeline, velocity, growth, forecast and commission |
| salescalc | 10 | profit, margin, markup, discounts, tax, break-even units, deal value, conversion rate, and commission |
| saleschecker | 10 | Sales checker helpers for conversion rate, order value, discounts, margins, targets, refunds, and performan... |
| salesconverter | 10 | conversion rate, revenue per visitor, lift, leads needed, funnel stage yield, and required traffic estimates |
| salesestimator | 10 | pipeline, conversion, revenue, quota, commission and forecast estimates |
| salesplanner | 10 | Sales planner helpers for quota tracking, pipeline coverage, activity targets, territory potential, ramp pl... |
| salesscheduler | 10 | call cadence, follow-up timing, meeting quotas, quota pacing, slot use, and pipeline coverage |
| salestracker | 10 | conversion, quota, pipeline, commission and forecast estimates |
| schedule | 9 | minutes since midnight, minutes between hh:mm times (approx, from hour/minute args), fo... |
| school | 8 | marks percent, grade name, CGPA to percent approx (x9.5, note: conversion varies by boa... |
| search | 9 | find, count, merge and rank whole-number lists |
| security | 8 | password scoring, safe comparison, masking, escaping and path checks |
| seismology | 8 | earthquake magnitude, energy, wave timing and classification helpers |
| semver | 10 | version numbers like "1.2.3" compared right |
| sensors | 8 | ADC raw to voltage/percent and back, LM35 temperature, ultrasonic distance, lux and hum... |
| seo | 10 | slugs, meta tags, keyword and length checks for search engines |
| sequences | 10 | arithmetic, geometric, Fibonacci and other number sequences |
| sewing | 9 | fabric metres for garment pieces, seam allowance, stitch density conversion, button spa... |
| shapes | 9 | area, perimeter and point tests for 2D shapes |
| sheet | 9 | spreadsheet column letters from a number (1=A, 26=Z, 27=AA) and back, cell name from co... |
| shipping | 15 | volumetric and chargeable weight, delivery day estimates, COD fees, package girth, and... |
| signals | 8 | frequency, wavelength, decibel and filter helpers |
| sleep | 14 | sleep cycles, wake time, sleep debt, naps, caffeine, score and recommended hours |
| soccer | 9 | points, results, scoring rates and formations |
| social | 10 | handles, hashtags, mentions, follower counts and post helpers |
| soil | 8 | pH, moisture, density, porosity, texture and nutrient helpers |
| solar | 15 | panel sizing, generation, savings, payback, roof area, battery, inverter and CO2 estimates |
| space3d | 10 | 3D points, vectors, spheres and boxes |
| sports | 8 | cricket, football, running and rating helpers |
| sql | 8 | single-quote escaping by doubling (built with a loop and chr) and quoted literal text,... |
| stats | 10 | average, median, sort for whole-number lists |
| stocks | 8 | profit/loss, return percent, weighted average buy price, dividend yield percent, PE rat... |
| storytelling | 8 | story structure, pacing and text analysis helpers |
| strings | 11 | extra text helpers |
| structuralanalyzer | 10 | section properties, stress, deflection, buckling and beam moments |
| structuralcalc | 10 | beam moments and deflection, section properties, stress, buckling, bearing pressure, steel weight, and wind... |
| structuralchecker | 10 | beam moment, shear and deflection, Euler buckling, axial and bending stress, slenderness, footing area and ... |
| structuralconverter | 10 | Structural engineering unit conversions between imperial and metric for stress, force, moment, pressure, le... |
| structuralestimator | 10 | concrete, rebar, beam, footing, masonry and material quantity estimates |
| structuralplanner | 10 | beam moments, shear, deflection, column buckling, section properties, slab concrete, rebar weight, footing ... |
| structuralscheduler | 10 | Structural scheduler helpers for activity durations, crews, float, concrete curing strength, rebar and pour... |
| structuraltracker | 10 | wind pressure, overturning and drive torque, bending stress, deflection, buckling, slenderness, bearing pre... |
| structures | 8 | beam, column and stress helpers for structural engineering |
| study | 9 | grades, marks, focus sessions and revision planning |
| sudoku | 9 | box number (0-8) and cell index (0-80) from row/col (each 0-8), row/col/box from cell i... |
| surgeryanalyzer | 10 | Nadler blood volume, Gross estimated and allowable blood loss, MAP, shock index, Surgical Apgar points and ... |
| surgerycalc | 10 | BMI, body surface area, blood volume and allowable loss, maintenance and Parkland fluids, creatinine cleara... |
| surgerychecker | 10 | pre-op risk scores, blood volume and allowable loss, fluids, and perioperative vitals estimates |
| surgeryconverter | 10 | catheter, pressure and length conversions plus blood volume, dosing, infusion, fluid and urine output estim... |
| surgeryestimator | 10 | blood volume and loss, perioperative fluids, transfusion, antibiotic prophylaxis, operating room cost, and ... |
| surgeryplanner | 10 | Surgery planner helpers for patient sizing, blood loss, fluids, fasting, scheduling, sutures, and transfusi... |
| surgeryscheduler | 10 | OR block utilization, turnover, cases that fit, estimated finish, overtime, idle gaps, allocation and overt... |
| surgerytracker | 10 | Surgery tracker helpers for operative duration, blood loss, urine output, theatre utilization, antibiotic r... |
| surveyinganalyzer | 10 | Surveying analyzer helpers for slope reduction, grades, curvature, stadia distance, and traverse closure ch... |
| surveyingcalc | 10 | Surveying calculation helpers for distance, leveling, corrections, scale, and earthwork volume |
| surveyingchecker | 10 | traverse and leveling closure, allowable misclosure, precision ratio, Bowditch correction, and field checks |
| surveyingconverter | 10 | Surveying converter helpers for distances, areas, angles, grades, and bearings |
| surveyingestimator | 10 | coordinate distance, reduced levels, gradients, cross-section area, earthwork volume, map scale, and tape c... |
| surveyingplanner | 10 | distances, levels, chain corrections, traverse closure, and earthwork area estimates |
| surveyingscheduler | 10 | crew-day, traverse, levelling and GPS timing, cost, progress and slack estimates |
| surveyingtracker | 10 | levelling, slope and gradient corrections, tacheometry, traverse closure and misclosure checks |
| svg | 9 | build SVG images as text (shapes, text and whole documents) |
| swimming | 8 | pace, speed, laps, calories and stroke helpers |
| tasks | 10 | to-do progress, priority, deadline and time helpers |
| tax | 10 | GST/VAT amounts, deductions, and India new-regime income tax estimates |
| telecom | 10 | phone numbers, SMS, call cost, data and signal helpers |
| telemetry | 8 | event rates, error rates, Apdex, EWMA smoothing, SLO burn rate, sampling and histogram buckets |
| tennis | 8 | scoring (points, games, sets, matches), serve percent and Elo ratings |
| testing | 3 | tiny assertions for your programs |
| text | 9 | slug, truncate, initials, camel/snake case, plural |
| textiles | 8 | fabric weight, yarn count, shrinkage and yardage helpers |
| texttable | 10 | plain-text ASCII tables, padded cells, rows and headers |
| thermalanalyzer | 10 | conduction, convection, radiation, thermal resistance, diffusivity, Biot and Fourier numbers, junction temp... |
| thermalcalc | 10 | heat energy, conduction, convection, radiation, thermal resistance, cooling and heatsink sizing |
| thermalchecker | 10 | temperature conversion, heat transfer, thermal resistance, junction temperature, and cooling estimates |
| thermalconverter | 10 | Celsius, Fahrenheit, Kelvin and Rankine conversions, temperature differences and thermal expansion estimates |
| thermalestimator | 10 | conduction, convection, radiation, heat capacity, cooling and electronics junction temperature estimates |
| thermalplanner | 10 | thermal planner helpers for conduction, convection, radiation, insulation, heating energy and cooling airfl... |
| thermalscheduler | 10 | steady-state temperature, power budgets, RC heating, throttling, DVFS power, duty cycle and cooldown estima... |
| thermaltracker | 10 | temperature conversion, dew point, heat transfer, expansion, heating energy and cooling estimates |
| thermodynamics | 8 | temperature, ideal gas, heat, efficiency and entropy helpers |
| thermodynamicsanalyzer | 10 | temperature conversion, ideal gas law, heat, Carnot efficiency, entropy, adiabatic change, molecular speed ... |
| thermodynamicscalc | 10 | ideal gas, heat, efficiency, entropy and expansion estimates |
| thermodynamicschecker | 10 | temperature conversion, ideal gas law, heat transfer, Carnot efficiency, conduction, expansion and entropy ... |
| thermodynamicsconverter | 10 | temperature scales and heat-energy units with absolute-zero guards |
| thermodynamicsestimator | 10 | ideal gas, Carnot efficiency, conduction, sensible and latent heat, adiabatic change, entropy, radiation an... |
| thermodynamicsplanner | 10 | Thermodynamics planner helpers for heat, gas, cycle efficiency, and phase-change estimates |
| thermodynamicsscheduler | 10 | Carnot and heat-pump limits, heating power, thermal time constants, conduction, radiation, ideal-gas pressu... |
| thermodynamicstracker | 10 | ideal-gas state, Carnot efficiency, heat transfer, entropy change, conduction, radiation, refrigerator COP,... |
| time | 5 | timing helpers |
| tourism | 8 | trip cost, budget, fuel, travel time, hotel and season helpers |
| traffic | 8 | flow, density, headway, spacing and traffic-signal helpers |
| transit | 8 | public transit trip, fare, wait and schedule helpers |
| translation | 9 | language name from code, right-to-left check, relative text length factor and expansion... |
| travel | 10 | trip distance, time, fuel, hotel and budget helpers |
| trees | 8 | binary and m-ary tree size, height and shape helpers |
| tribology | 8 | friction, wear and lubrication helpers |
| trig | 10 | angles, sine, cosine, tangent and right-triangle helpers |
| typography | 9 | pt/px/rem conversions, line height, characters per line, reading time, heading scale, a... |
| underwritinganalyzer | 10 | loss, expense and combined ratios, pure premium, expected claims, gross premium loading, retention, underwr... |
| underwritingcalc | 10 | Underwriting calculation helpers for loss ratios, premium loading, borrower ratios, and risk scoring |
| underwritingchecker | 10 | Underwriting checker helpers for debt ratios, loan-to-value, expected loss, affordability, reserves, premiu... |
| underwritingconverter | 10 | net/gross premium, modal premium, rate per thousand, loss and combined ratios, loadings, policy term and ri... |
| underwritingestimator | 10 | debt-to-income, loan-to-value, premium loading, expected loss, loss and combined ratios, coverage, loan pay... |
| underwritingplanner | 10 | loss, expense and combined ratios, pure and risk premiums, credibility, rate indication, cession, retention... |
| underwritingscheduler | 10 | case throughput, staffing, backlog, SLA, utilization, priority and turnaround estimates for insurance under... |
| underwritingtracker | 10 | loss, expense and combined ratios, underwriting profit, required premium, quote-to-bind and retention rates... |
| units | 9 | km/miles, temperature, weight, bytes, duration |
| urls | 7 | URL encode/decode, query values, HTML escape |
| usernames | 10 | validate, clean, suggest and score usernames |
| validation | 8 | check email, Indian phone, URL, PIN, password |
| vectors | 10 | 2D and 3D vector maths helpers |
| veterinary | 8 | energy, dosing, fluids, age and body-condition helpers for animals |
| vibration | 8 | natural frequency, damping, period and amplitude helpers for vibrating systems |
| visaanalyzer | 10 | approval rates, stay and overstay days, funds checks, document completeness, eligibility scoring, and proce... |
| visacalc | 10 | Visa calculation helpers for fees, funds, stay limits, overstay fines, passport validity, processing time, ... |
| visachecker | 10 | funds needed, stay days, overstay fines, processing time and approval score estimates |
| visaconverter | 10 | stay-duration conversions, Schengen 90/180 remaining days, fee currency conversion, overstay fines and pass... |
| visaestimator | 10 | processing time, total cost, financial requirement, approval score, deadlines, validity, currency conversio... |
| visaplanner | 10 | application costs, proof of funds, document and readiness scores, processing timelines, overstay and validi... |
| visascheduler | 10 | Visa scheduler helpers for expiry countdowns, renewal timing, fees, document readiness, slot chances, and q... |
| visatracker | 10 | deadlines, processing progress, validity, entries, documents, fees, and readiness estimates |
| visioncare | 8 | dioptre, vertex distance, visual acuity and reading-add helpers |
| volcanology | 8 | eruption size, lava flow, viscosity and cooling helpers |
| walkability | 8 | scores, walk times, steps, calories and sidewalk coverage |
| warehousing | 8 | pallet, rack, stock and reorder helpers |
| warehousinganalyzer | 10 | storage utilization, pallet capacity, throughput, picking accuracy, dock and cost estimates |
| warehousingcalc | 10 | Warehousing calculation helpers for storage utilization, pallet positions, dock capacity, picking, inventor... |
| warehousingchecker | 10 | storage utilization, pallet needs, inventory and picking accuracy, throughput, shrinkage and stock cover ch... |
| warehousingconverter | 10 | pallet, carton, cubic volume, weight, rack, and throughput conversions |
| warehousingestimator | 10 | pallet positions, storage space and capacity, cubic utilization, dock doors, forklifts, labour hours, stora... |
| warehousingplanner | 10 | Warehousing planner helpers for pallet positions, rack bays, dock doors, labor, space use, and inventory flow |
| warehousingscheduler | 10 | Warehousing scheduler helpers for pick rates, staffing, dock utilization, waves, trucks, overtime, and labo... |
| warehousingtracker | 10 | storage utilization, pallet positions, days of stock, reorder point, turnover, picking accuracy, cube use, ... |
| weather | 10 | dew point, heat index, wind chill, wind/rain/UV scales |
| web | 5 | website shortcuts (generator is the default) |
| weddinganalyzer | 10 | budget, guests, catering, venue, savings and vendor tip estimates |
| weddingcalc | 10 | wedding budget, guest, venue, catering, bar, seating and timeline planning estimates |
| weddingchecker | 10 | budget per guest, catering, tables, chairs, venue fit, drinks, cake, deposits, savings time and expected RS... |
| weddingconverter | 10 | guests to tables, bottles, cake, food, venue area, budget, dress sizes, ring size and invitations |
| weddingestimator | 10 | Wedding estimator helpers for total budgets, per-guest costs, catering, seating, capacity, contingency, cat... |
| weddingplanner | 10 | budget totals, catering and seating estimates, invitations, cake and drinks quantities |
| weddingscheduler | 10 | Wedding scheduler helpers for timelines, buffers, seating, RSVPs, budgets, drinks, and meal planning |
| weddingtracker | 10 | budget per guest, RSVP and attendance estimates, seating, vendor payments, savings pace, and checklist prog... |
| welding | 8 | heat input, weld geometry, filler and carbon-equivalent helpers |
| wholesaleanalyzer | 10 | unit cost, margins, markup, break-even, inventory turnover, EOQ, reorder point, discounts and bulk savings |
| wholesalecalc | 10 | Wholesale calculation helpers for bulk pricing, margins, freight, landed cost, MOQ, tiers, break-even and r... |
| wholesalechecker | 10 | landed cost, margin, MOQ checks, case/pallet quantities, freight and discount break-even estimates |
| wholesaleconverter | 10 | unit and case pricing, markup and margin, bulk discounts, pallet quantities, break-even units, and inventor... |
| wholesaleestimator | 10 | landed cost, margin and markup pricing, break-even, order totals, volume discounts, inventory turnover, reo... |
| wholesaleplanner | 10 | bulk pricing, margins, EOQ, reorder points, landed cost and case-pack planning |
| wholesalescheduler | 10 | fill rate, picker staffing, truck loads, dock slots, stock cover and reorder timing for wholesale warehouses |
| wholesaletracker | 10 | landed cost, margin, markup pricing, reorder point, stock cover, case packs, bulk discounts, profit, turnov... |
| wildlife | 8 | animal metabolism, population growth, diversity and conservation helpers |
| windpower | 8 | turbine power, rotor, tip-speed, energy and wind-scale helpers |
| words | 8 | palindrome, anagram, edit distance, word counts |
| yoga | 14 | breath cycles, session calories, pose holds, sun salutation time, flexibility, balance... |
| zoologyanalyzer | 10 | metabolic rate, body surface, population estimates, wing loading, feeding, survival and stride speed |
| zoologycalc | 10 | Kleiber metabolic rate, allometric heart rate, surface area, mark-recapture, logistic growth, fish conditio... |
| zoologychecker | 10 | fish condition, metabolic scaling, population estimates, wing loading, Q10 temperature correction and diver... |
| zoologyconverter | 9 | animal mass, length, speed, temperature, dose and metabolic conversions for field and lab work |
| zoologyestimator | 10 | allometric metabolism, heart rate, surface area, locomotion, wing loading, feeding, reproduction, and popul... |
| zoologyplanner | 10 | Zoology planner helpers for enclosure sizing, feeding, water, keeper time, breeding, carrying capacity, hab... |
| zoologyscheduler | 10 | Zoology scheduler helpers for feeding intervals, keeper workload, cleaning rounds, vet checks, and shift pl... |
| zoologytracker | 9 | population estimates, density, capture rates, metabolism, home range, movement and survival |


903 libraries, 8733 functions. Examples: `libraries/examples/`
(one per library). Tests: `tests/libraries_test.py`.
`./scargox libs` lists them. `./scargox add math` copies one into
your project's `scargox_packages/` and records it in `scargox.toml`;
`./scargox add <folder>` and `./scargox add <git-url>` install local
and git packages the same way.

Honest limits: patterns is a simple pattern language (`*`, `?`,
`[a-z]`, `[!0-9]`, `\` escape), not full regex. stats/data lists
hold whole numbers. image reads/writes PPM (P3) text pictures.
audio writes WAV at 22050 Hz. sha256 is real SHA-256 (checked
against test vectors) but is not a password hash. config is
INI/TOML-lite (key=value, [sections], no arrays/nesting).
markdown_to_html covers headings/bold/italic/code/links/lists
only. semver is numeric major.minor.patch (no pre-release
tags). search/graph/stats lists hold whole numbers; sorting
is insertion sort for small lists. hash/encoding are
fingerprints and puzzles, not security.

Honest count: Rust has ~150k crates, Python ~500k packages. Scargox
does not match that count. The win is that these are built in,
tested, and need zero install.
