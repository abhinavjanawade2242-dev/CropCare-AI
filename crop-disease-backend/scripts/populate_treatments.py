"""
Populate data/treatments.json with expert agronomic treatment data for all 38
PlantVillage classes plus Paddy, Coconut, and Arecanut crops.
"""
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
TREATMENTS_FILE = BASE_DIR / "data" / "treatments.json"

TREATMENTS_DATA = {
    # ------------------ PADDY / COCONUT / ARECANUT (KEY LOCAL CROPS) ------------------
    "Paddy_Blast": {
        "cultural": [
            "Use locally recommended blast-resistant paddy varieties.",
            "Avoid excessive split or basal application of nitrogenous fertilizers.",
            "Maintain optimal field drainage and avoid dense plant spacing."
        ],
        "chemical": [
            "Apply Tricyclazole 75% WP @ 0.6 g/L or Carbendazim 50% WP @ 1 g/L at early symptom detection.",
            "Follow local university/KVK spray schedules and observe pre-harvest intervals."
        ],
        "biological": [
            "Apply Pseudomonas fluorescens @ 2.5 kg/ha mixed with well-rotted farmyard manure."
        ],
        "prevention": [
            "Treat seeds with Carbendazim @ 2 g/kg of seed before nursery sowing.",
            "Destroy infected crop residues and remove weed hosts from bunds."
        ]
    },
    "Coconut_Gray_Leaf_Spot": {
        "cultural": [
            "Prune and safely burn heavily diseased lower senescent fronds.",
            "Apply balanced NPK nutrition supplemented with potassium and magnesium to strengthen palm resistance.",
            "Ensure proper plantation drainage to reduce ambient canopy humidity."
        ],
        "chemical": [
            "Spray crowns with 1% Bordeaux mixture or Mancozeb @ 2 g/L during pre-monsoon and post-monsoon.",
            "Consult local horticultural officer for root feeding options if foliar spray is difficult."
        ],
        "biological": [
            "Soil application of Trichoderma viride enriched organic compost around root basins."
        ],
        "prevention": [
            "Maintain recommended palm spacing (7.5m x 7.5m) for adequate sunlight penetration.",
            "Avoid water stagnation and plant stress during prolonged dry spells."
        ]
    },
    "Arecanut_Mahali": {
        "cultural": [
            "Collect and destroy fallen infected nuts and dry bunches from palm crowns.",
            "Ensure proper drainage channels in plantations before monsoon onset to prevent water stagnation.",
            "Cover bunches with polythene covers (hanging technique) prior to monsoon rains."
        ],
        "chemical": [
            "Spray 1% Bordeaux mixture proactively before South-West monsoon onset.",
            "Apply a second spray of Bordeaux mixture or Copper Oxychloride @ 3 g/L after 40-45 days if rainfall continues."
        ],
        "biological": [
            "Apply Trichoderma-enriched organic cakes around palm base at the start of monsoon."
        ],
        "prevention": [
            "Clean and sanitize crowns before monsoon arrival.",
            "Ensure phytosanitary disposal of rotting palm material."
        ]
    },
    "Tomato_Early_Blight": {
        "cultural": [
            "Remove and destroy infected lower leaves showing concentric rings.",
            "Implement drip irrigation; avoid overhead watering that wets foliage.",
            "Stake plants to keep foliage elevated away from damp soil."
        ],
        "chemical": [
            "Apply Mancozeb @ 2.5 g/L or Chlorothalonil @ 2 g/L on initial symptom appearance.",
            "In severe outbreaks, alternate with systemic fungicides like Azoxystrobin or Difenoconazole."
        ],
        "biological": [
            "Apply Bacillus subtilis or Trichoderma harzianum as bio-protective foliar sprays."
        ],
        "prevention": [
            "Practice 3-year crop rotation avoiding solanaceous crops.",
            "Mulch soil around plants to prevent pathogen spores from splashing onto lower leaves."
        ]
    },

    # ------------------ PLANTVILLAGE: APPLE ------------------
    "Apple___Apple_scab": {
        "cultural": [
            "Rake and destroy fallen leaves in autumn to disrupt the overwintering fungal cycle.",
            "Prune canopies to improve air circulation and accelerate drying of leaf surfaces.",
            "Select scab-resistant apple cultivars (e.g., Liberty, Prima) where viable."
        ],
        "chemical": [
            "Apply protective fungicides such as Captan or Mancozeb starting at green-tip bud stage.",
            "Use sterol-inhibiting fungicides (e.g., Myclobutanil) curatively during early infection periods."
        ],
        "biological": [
            "Foliar applications of Bacillus amyloliquefaciens or sulfur formulations during early season."
        ],
        "prevention": [
            "Monitor orchard temperature and leaf wetness hours using Mills infection periods.",
            "Apply urea (5%) spray to orchard floor in late autumn to speed leaf decomposition."
        ]
    },
    "Apple___Black_rot": {
        "cultural": [
            "Prune out dead wood, fire blight strikes, and mummified fruit that harbor the fungus.",
            "Burn or deeply bury all pruned branches away from the orchard perimeter."
        ],
        "chemical": [
            "Apply Captan or Thiophanate-methyl from petal fall through harvest following label instructions.",
            "Rotate fungicides to prevent resistance development."
        ],
        "biological": [
            "Utilize copper-based protective sprays early in the dormant season."
        ],
        "prevention": [
            "Avoid wounding bark or fruit during harvesting and mowing operations.",
            "Maintain overall tree vigor through balanced fertilization and proper pruning."
        ]
    },
    "Apple___Cedar_apple_rust": {
        "cultural": [
            "Eradicate nearby red cedar and juniper trees within 1 to 2 miles of the orchard if feasible.",
            "Prune galls from nearby ornamental junipers during late winter before spore maturation."
        ],
        "chemical": [
            "Apply Myclobutanil or Mancozeb sprays from pink bud stage through petal fall.",
            "Ensure coverage during warm, wet spring weather when cedar galls release orange gelatinous horns."
        ],
        "biological": [
            "Use bio-fungicides based on Serenade (Bacillus subtilis) as preventive contact sprays."
        ],
        "prevention": [
            "Plant rust-resistant apple varieties such as Enterprise, Freedom, or Liberty.",
            "Inspect surrounding windbreaks for alternate host juniper galls."
        ]
    },
    "Apple___healthy": {
        "cultural": [
            "Maintain regular orchard pruning to allow optimal sun penetration.",
            "Provide balanced NPK fertilization based on annual soil tests."
        ],
        "chemical": [
            "No chemical fungicides or bactericides required for healthy foliage."
        ],
        "biological": [
            "Encourage beneficial predators and maintain pollinator-friendly ground cover."
        ],
        "prevention": [
            "Conduct routine weekly scouting for early signs of leaf spot or pest emergence.",
            "Maintain clean orchard floor sanitation and proper drip irrigation."
        ]
    },

    # ------------------ PLANTVILLAGE: BLUEBERRY ------------------
    "Blueberry___healthy": {
        "cultural": [
            "Maintain acidic soil pH (4.5 to 5.2) with sulfur amendments and pine bark mulch.",
            "Prune older non-productive canes annually to foster vigorous new shoots."
        ],
        "chemical": [
            "No chemical treatment necessary for healthy bushes."
        ],
        "biological": [
            "Promote mycorrhizal associations in the root zone with organic pine mulch."
        ],
        "prevention": [
            "Maintain drip irrigation and avoid overhead sprinkling.",
            "Regular scouting for leaf spots, stem cankers, or aphid vectors."
        ]
    },

    # ------------------ PLANTVILLAGE: CHERRY ------------------
    "Cherry_(including_sour)___Powdery_mildew": {
        "cultural": [
            "Prune dense canopies to maximize air flow and reduce microclimatic humidity.",
            "Remove water sprouts and suckers that are particularly vulnerable to mildew."
        ],
        "chemical": [
            "Apply wettable sulfur or Quinoxyfen at petal fall and shuck fall.",
            "Rotate with Myclobutanil or Potassium bicarbonate sprays if disease pressure is high."
        ],
        "biological": [
            "Spray potassium bicarbonate or neem oil based formulations as eco-friendly eradicants."
        ],
        "prevention": [
            "Avoid excessive early-season nitrogen that creates succulent, mildew-susceptible growth.",
            "Inspect young leaves on branch terminals regularly."
        ]
    },
    "Cherry_(including_sour)___healthy": {
        "cultural": [
            "Maintain balanced fertilization and ensure good orchard drainage.",
            "Prune during dry dormant periods to minimize wound infection risks."
        ],
        "chemical": [
            "No chemical application required."
        ],
        "biological": [
            "Preserve predatory mites and natural beneficial insect populations."
        ],
        "prevention": [
            "Monitor tree vigor and inspect foliage weekly during growing season."
        ]
    },

    # ------------------ PLANTVILLAGE: CORN (MAIZE) ------------------
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot": {
        "cultural": [
            "Practice minimum 1 to 2 year crop rotation with non-host crops like soybean.",
            "Plow under or chop crop residues to speed fungal decomposition in high-tillage fields."
        ],
        "chemical": [
            "Apply strobilurin (Azoxystrobin, Pyraclostrobin) or triazole (Propiconazole) fungicides at tasseling stage (VT/R1).",
            "Spray when lesions reach the third leaf below the ear before tasseling."
        ],
        "biological": [
            "Seed treatment with bio-fungicides containing Trichoderma or Bacillus species."
        ],
        "prevention": [
            "Select corn hybrids with high resistance ratings against gray leaf spot.",
            "Avoid overly dense planting that traps high humidity inside the canopy."
        ]
    },
    "Corn_(maize)___Common_rust_": {
        "cultural": [
            "Plant corn early to escape peak spore dispersal from southern rust migrations.",
            "Ensure proper field drainage and weed management."
        ],
        "chemical": [
            "Apply triazole-based fungicides (e.g., Tebuconazole or Propiconazole) if pustules appear before silking.",
            "Follow economic threshold guidelines before applying foliar fungicides."
        ],
        "biological": [
            "Utilize bio-stimulants and foliar bio-fungicides to strengthen leaf cuticle integrity."
        ],
        "prevention": [
            "Select resistant or tolerant commercial corn hybrids.",
            "Monitor regional rust forecast bulletins and crop scouting alerts."
        ]
    },
    "Corn_(maize)___Northern_Leaf_Blight": {
        "cultural": [
            "Incorporate crop residues by deep tillage to reduce primary inocula.",
            "Rotate fields with non-grass crops such as legumes or brassicas."
        ],
        "chemical": [
            "Foliar application of Mancozeb, Azoxystrobin, or Propiconazole at first sign of cigar-shaped lesions.",
            "Ensure treatment reaches ear leaves prior to silking stage."
        ],
        "biological": [
            "Apply antagonistic fungal seed dressings (Trichoderma harzianum)."
        ],
        "prevention": [
            "Plant resistant hybrids carrying Ht gene resistance.",
            "Scout lower leaves during cool, overcast, and humid weather conditions."
        ]
    },
    "Corn_(maize)___healthy": {
        "cultural": [
            "Maintain recommended plant spacing and balanced NPK fertility.",
            "Ensure adequate water availability during silking and grain fill stages."
        ],
        "chemical": [
            "No chemical sprays needed."
        ],
        "biological": [
            "Support healthy soil microbiome through minimal tillage and crop rotation."
        ],
        "prevention": [
            "Conduct routine field scouting across field diagonals every 7-10 days."
        ]
    },

    # ------------------ PLANTVILLAGE: GRAPE ------------------
    "Grape___Black_rot": {
        "cultural": [
            "Prune out mummified berries from vines and destroy ground-fallen mummies.",
            "Trellis vines properly and prune foliage to promote rapid leaf drying."
        ],
        "chemical": [
            "Apply Mancozeb, Captan, or Myclobutanil starting at early bud break through 4 weeks post-bloom.",
            "Follow strict spray schedules during warm rain periods."
        ],
        "biological": [
            "Copper hydroxide or bio-fungicidal sprays (Bacillus subtilis) for organic vineyards."
        ],
        "prevention": [
            "Remove all wild Vitis species from bordering hedgerows.",
            "Ensure open canopy training systems such as Scott Henry or VSP."
        ]
    },
    "Grape___Esca_(Black_Measles)": {
        "cultural": [
            "Prune infected cordons or vines back to healthy white wood.",
            "Disinfect pruning shears with 70% alcohol or 10% bleach between cuts.",
            "Apply wound sealant (e.g., latex paint or pruning paste) to large cuts."
        ],
        "chemical": [
            "No curative systemic chemical treatment once wood is infected; apply protective fungicides to pruning wounds.",
            "Treat fresh pruning cuts immediately with Thiophanate-methyl or boron pastes."
        ],
        "biological": [
            "Apply Trichoderma-based pruning wound protectants (e.g., Trichoderma atroviride)."
        ],
        "prevention": [
            "Delay pruning until late winter when wound susceptibility is lower.",
            "Replace vines displaying severe apoplexy or trunk dieback."
        ]
    },
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)": {
        "cultural": [
            "Remove infected leaves and defoliated debris from the vineyard floor.",
            "Thin canopy shoots and cluster-zone leaves to improve airflow."
        ],
        "chemical": [
            "Spray Copper Oxychloride @ 2.5 g/L or Mancozeb @ 2 g/L after harvest and during wet spells.",
            "Rotate with strobilurin fungicides if symptoms appear on table grapes."
        ],
        "biological": [
            "Foliar spray of neem-based botanical formulations or bio-control agents."
        ],
        "prevention": [
            "Keep canopy open and maintain good weed-free strip under vine rows.",
            "Avoid excessive overhead irrigation."
        ]
    },
    "Grape___healthy": {
        "cultural": [
            "Maintain balanced shoot positioning, suckering, and canopy management.",
            "Irrigate efficiently using drip lines based on evapotranspiration data."
        ],
        "chemical": [
            "No chemical intervention required for healthy grape leaves."
        ],
        "biological": [
            "Conserve predatory mites (Phytoseiidae) to prevent mite flare-ups."
        ],
        "prevention": [
            "Inspect vine leaves and bunches routinely for signs of mildew or rot."
        ]
    },

    # ------------------ PLANTVILLAGE: ORANGE / CITRUS ------------------
    "Orange___Haunglongbing_(Citrus_greening)": {
        "cultural": [
            "Promptly eradicate and burn trees testing positive for HLB to protect adjacent groves.",
            "Provide balanced foliar micronutrients (zinc, iron, manganese) to sustain vigor of lightly infected trees."
        ],
        "chemical": [
            "Intensively control the Asian Citrus Psyllid vector using Imidacloprid, Thiamethoxam, or Chlorpyrifos.",
            "Apply coordinated area-wide pesticide sprays with neighboring citrus growers."
        ],
        "biological": [
            "Release parasitoid wasps (Tamarixia radiata) for biological suppression of psyllids."
        ],
        "prevention": [
            "Plant only certified disease-free nursery stock grown in insect-proof screenhouses.",
            "Never transport citrus budwood or seedlings from quarantine-restricted zones."
        ]
    },

    # ------------------ PLANTVILLAGE: PEACH ------------------
    "Peach___Bacterial_spot": {
        "cultural": [
            "Prune out twigs showing spring cankers before bud break.",
            "Avoid planting windbreak trees that reduce sunlight or cause severe shading."
        ],
        "chemical": [
            "Apply copper bactericides during dormant season and bud-swell stage.",
            "Apply low-dose oxytetracycline or dodine sprays during petal fall through cover sprays."
        ],
        "biological": [
            "Utilize bacteriophage treatments where commercially available."
        ],
        "prevention": [
            "Select bacterial spot-resistant cultivars (e.g., Redhaven, Biscoe, Reliance).",
            "Plant orchards on well-drained lighter soils with windbreaks to reduce windblown sand abrasion."
        ]
    },
    "Peach___healthy": {
        "cultural": [
            "Prune annually in early spring to an open center (vase) structure.",
            "Thin fruit appropriately to prevent tree exhaustion and branch breakage."
        ],
        "chemical": [
            "No chemical application required."
        ],
        "biological": [
            "Encourage beneficial predators for aphid and moth control."
        ],
        "prevention": [
            "Regularly inspect leaf undersides and bark for pest or disease signs."
        ]
    },

    # ------------------ PLANTVILLAGE: PEPPER (BELL) ------------------
    "Pepper,_bell___Bacterial_spot": {
        "cultural": [
            "Remove and destroy infected plants showing water-soaked necrotic leaf spots.",
            "Avoid handling plants or working in fields when foliage is wet from dew or rain."
        ],
        "chemical": [
            "Spray Copper Hydroxide combined with Mancozeb to enhance copper bactericidal efficacy.",
            "Apply early in morning to ensure quick drying."
        ],
        "biological": [
            "Use bio-control agents such as Bacillus subtilis or plant defense activators (Acibenzolar-S-methyl)."
        ],
        "prevention": [
            "Use certified disease-free, hot-water-treated seeds or resistant hybrid cultivars (e.g., X10R varieties).",
            "Maintain at least a 2-year rotation away from pepper, tomato, and eggplant."
        ]
    },
    "Pepper,_bell___healthy": {
        "cultural": [
            "Ensure well-drained beds and uniform drip irrigation.",
            "Apply balanced nitrogen and calcium to prevent blossom end rot."
        ],
        "chemical": [
            "No chemical fungicides or bactericides required."
        ],
        "biological": [
            "Encourage parasitic wasps and lady beetles for natural insect management."
        ],
        "prevention": [
            "Inspect plants weekly for signs of bacterial spot or mosaic symptoms."
        ]
    },

    # ------------------ PLANTVILLAGE: POTATO ------------------
    "Potato___Early_blight": {
        "cultural": [
            "Avoid overhead irrigation and irrigate early in the morning so leaves dry quickly.",
            "Ensure balanced fertilization; nitrogen and potassium deficits exacerbate susceptibility.",
            "Harvest tubers only after vine maturity and skin set."
        ],
        "chemical": [
            "Apply protectant fungicides like Mancozeb @ 2 g/L or Chlorothalonil @ 2.5 g/L at first sign.",
            "Rotate with systemic fungicides (Azoxystrobin, Difenoconazole) during rapid vine growth."
        ],
        "biological": [
            "Spray Trichoderma or bio-fungicide formulations to suppress foliar sporulation."
        ],
        "prevention": [
            "Use certified disease-free seed tubers.",
            "Rotate crops for at least 2-3 years with non-solanaceous crops.",
            "Destroy potato cull piles and volunteer potato plants near fields."
        ]
    },
    "Potato___Late_blight": {
        "cultural": [
            "Destroy and bury all cull piles immediately before planting season.",
            "Hill soil adequately over tubers to prevent zoospores from washing down into tubers.",
            "Kill vines 2 weeks prior to harvest using flail shredders or approved desiccant."
        ],
        "chemical": [
            "Apply Cymoxanil + Mancozeb, Metalaxyl-M, or Dimethomorph as preventive systemic treatment.",
            "In high-risk wet weather (temperatures 15-22°C with >90% RH), spray every 5-7 days."
        ],
        "biological": [
            "Bio-protective sprays of copper octanoate or Bacillus amyloliquefaciens in organic farming."
        ],
        "prevention": [
            "Plant only certified disease-free seed potatoes.",
            "Select blight-resistant cultivars (e.g., Kufri Girdhari, Defender).",
            "Monitor regional late blight forecasting networks (e.g., BlightCast)."
        ]
    },
    "Potato___healthy": {
        "cultural": [
            "Maintain regular hilling and weed-free ridges.",
            "Provide steady drip irrigation to prevent moisture fluctuation."
        ],
        "chemical": [
            "No chemical sprays needed."
        ],
        "biological": [
            "Support beneficial soil microbes through compost addition."
        ],
        "prevention": [
            "Scout weekly for Colorado potato beetle, aphids, and foliar lesions."
        ]
    },

    # ------------------ PLANTVILLAGE: RASPBERRY ------------------
    "Raspberry___healthy": {
        "cultural": [
            "Prune out floricanes immediately after fruiting to improve canopy light and airflow.",
            "Trellis canes upright and mulch row bases with clean organic mulch."
        ],
        "chemical": [
            "No chemical intervention needed."
        ],
        "biological": [
            "Support native pollinators and predatory insects."
        ],
        "prevention": [
            "Avoid overhead sprinkler irrigation and scout for cane borers or rust spots."
        ]
    },

    # ------------------ PLANTVILLAGE: SOYBEAN ------------------
    "Soybean___healthy": {
        "cultural": [
            "Maintain optimal seeding rate and narrow row spacing for early canopy closure.",
            "Ensure proper Bradyrhizobium nodulation at planting."
        ],
        "chemical": [
            "No chemical application required."
        ],
        "biological": [
            "Preserve soil health through no-till or reduced-tillage practices."
        ],
        "prevention": [
            "Scout fields periodically for defoliating caterpillars and frogeye leaf spots."
        ]
    },

    # ------------------ PLANTVILLAGE: SQUASH ------------------
    "Squash___Powdery_mildew": {
        "cultural": [
            "Space plants widely to prevent dense overlapping leaves and improve sunlight penetration.",
            "Remove and compost severely infected older leaves at base of plants."
        ],
        "chemical": [
            "Apply sulfur-based fungicides, Myclobutanil, or Triflumizole at initial sign of white powdery spots.",
            "Rotate chemical classes to prevent fungal resistance."
        ],
        "biological": [
            "Spray potassium bicarbonate (3 g/L) or 10% milk-water solution or neem oil formulations."
        ],
        "prevention": [
            "Plant powdery mildew-resistant squash cultivars.",
            "Avoid applying excess nitrogen which produces excessive soft foliage."
        ]
    },

    # ------------------ PLANTVILLAGE: STRAWBERRY ------------------
    "Strawberry___Leaf_scorch": {
        "cultural": [
            "Renovate strawberry beds after harvest by mowing foliage and removing dead leaves.",
            "Avoid overhead irrigation; use drip irrigation beneath plastic or straw mulch."
        ],
        "chemical": [
            "Apply Captan, Thiophanate-methyl, or Copper fungicides during early spring growth.",
            "Follow pre-harvest interval restrictions carefully on bearing fruit."
        ],
        "biological": [
            "Foliar bio-fungicides based on Bacillus subtilis."
        ],
        "prevention": [
            "Plant certified disease-free strawberry crowns.",
            "Ensure well-drained raised beds and maintain adequate plant spacing."
        ]
    },
    "Strawberry___healthy": {
        "cultural": [
            "Keep beds clean and mulched with clean straw or black plastic mulch.",
            "Remove runners on non-propagated plants to direct vigor into fruit production."
        ],
        "chemical": [
            "No chemicals needed."
        ],
        "biological": [
            "Preserve natural predatory mites that feed on spider mites."
        ],
        "prevention": [
            "Scout crowns and leaf undersides weekly for mites and leaf spots."
        ]
    },

    # ------------------ PLANTVILLAGE: TOMATO ------------------
    "Tomato___Bacterial_spot": {
        "cultural": [
            "Avoid working in tomato fields when leaves are wet to prevent bacterial transmission.",
            "Prune lower suckers using sanitized shears to improve airflow.",
            "Eliminate solanaceous weeds (nightshade) around field borders."
        ],
        "chemical": [
            "Apply Copper Hydroxide @ 2 g/L mixed with Mancozeb @ 2 g/L for synergistic bacterial control.",
            "Apply proactively during warm rainy weather."
        ],
        "biological": [
            "Apply commercial bacteriophage sprays specific to Xanthomonas species in evening hours."
        ],
        "prevention": [
            "Use certified pathogen-free seeds treated with hot water or hydrochloric acid.",
            "Practice 2 to 3-year crop rotation avoiding peppers and eggplants."
        ]
    },
    "Tomato___Early_blight": {
        "cultural": [
            "Stake or cage indeterminate plants to keep foliage elevated off soil.",
            "Prune infected bottom leaves showing concentric 'bullseye' target patterns.",
            "Mulch heavily around plant bases to prevent soil splash."
        ],
        "chemical": [
            "Apply Chlorothalonil @ 2 g/L or Mancozeb @ 2.5 g/L at first sign of lower leaf yellowing/spots.",
            "Rotate with Difenoconazole or Azoxystrobin every 7-10 days under wet conditions."
        ],
        "biological": [
            "Apply Bacillus subtilis or Trichoderma-based bio-fungicides."
        ],
        "prevention": [
            "Practice a 3-year crop rotation with non-solanaceous crops.",
            "Destroy all crop debris and volunteer plants after the final harvest."
        ]
    },
    "Tomato___Late_blight": {
        "cultural": [
            "Promptly rogue out and destroy plants showing dark, water-soaked lesions with white mold on undersides.",
            "Avoid overhead irrigation; keep foliage completely dry using drip emitters."
        ],
        "chemical": [
            "Apply systemic fungicides: Dimethomorph, Metalaxyl-M, or Cymoxanil + Mancozeb.",
            "Spray immediately when regional weather conditions favor Phytophthora infestans (cool, foggy, moist)."
        ],
        "biological": [
            "Use copper-based bio-approved fungicides or bio-fungicide protectants."
        ],
        "prevention": [
            "Plant resistant tomato cultivars (e.g., Mountain Magic, Defiant, Iron Lady).",
            "Do not plant tomatoes in close proximity to potato fields."
        ]
    },
    "Tomato___Leaf_Mold": {
        "cultural": [
            "Increase greenhouse/high tunnel ventilation and air circulation with horizontal fans.",
            "Keep relative humidity below 85% by heating and venting simultaneously.",
            "Water early in the day directly into the root zone."
        ],
        "chemical": [
            "Apply fungicides such as Copper Hydroxide, Chlorothalonil, or Boscalid.",
            "Ensure thorough coverage of both upper and lower leaf surfaces."
        ],
        "biological": [
            "Apply bio-fungicides containing Bacillus amyloliquefaciens to suppress Passalora fulva."
        ],
        "prevention": [
            "Choose greenhouse tomato varieties with Cf resistance genes.",
            "Disinfect greenhouse surfaces, stakes, and twine between cropping cycles."
        ]
    },
    "Tomato___Septoria_leaf_spot": {
        "cultural": [
            "Remove lower infected leaves with small circular spots containing dark specks (pycnidia).",
            "Apply 2-3 inches of organic or plastic mulch around the stem base.",
            "Stake plants to maximize distance between soil and foliage."
        ],
        "chemical": [
            "Apply protective sprays of Chlorothalonil @ 2 g/L or Copper fungicides.",
            "Begin applications as soon as the first fruit clusters set."
        ],
        "biological": [
            "Apply bio-protective sprays based on Bacillus subtilis or copper soap."
        ],
        "prevention": [
            "Practice minimum 2-year rotation away from tomatoes and potatoes.",
            "Clear and burn all fallen leaves and diseased vines after harvest."
        ]
    },
    "Tomato___Spider_mites Two-spotted_spider_mite": {
        "cultural": [
            "Hose down dusty perimeter roads; dust promotes spider mite outbreaks.",
            "Overhead misting during hottest hours can suppress mite reproduction temporarily.",
            "Remove severely infested plants or branch clusters."
        ],
        "chemical": [
            "Apply selective miticides like Spiromesifen, Abamectin, or Bifenazate.",
            "Rotate chemical modes of action to prevent rapid resistance buildup."
        ],
        "biological": [
            "Release predatory mites (Phytoseiulus persimilis or Neoseiulus californicus).",
            "Apply horticultural mineral oils or insecticidal soaps directly to leaf undersides."
        ],
        "prevention": [
            "Scout leaf undersides using a 10x hand lens for fine stippling and webbing.",
            "Avoid broad-spectrum pyrethroid sprays that eliminate natural mite predators."
        ]
    },
    "Tomato___Target_Spot": {
        "cultural": [
            "Improve air movement by pruning suckers and maintaining proper in-row spacing.",
            "Avoid wetting leaves during evening or nighttime irrigation."
        ],
        "chemical": [
            "Apply fungicides effective against Corynespora cassiicola: Azoxystrobin, Chlorothalonil, or Famoxadone.",
            "Ensure full coverage through dense inner canopies."
        ],
        "biological": [
            "Use bio-control agents and bio-stimulants that increase plant cuticle resistance."
        ],
        "prevention": [
            "Sanitize trellising stakes and greenhouse wires.",
            "Rotate crops and avoid successive tomato plantings in the same bed."
        ]
    },
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": {
        "cultural": [
            "Immediately rogue out and bag infected plants exhibiting stunted yellow curled leaves.",
            "Install 50-mesh insect-proof netting in seedling nurseries and greenhouse vents.",
            "Use yellow sticky traps (1 trap per 100 sq meters) to monitor and mass-trap whiteflies."
        ],
        "chemical": [
            "Control the Bemisia tabaci whitefly vector using Imidacloprid, Acetamiprid, or Spirotetramat.",
            "Rotate insecticide classes to avoid whitefly insecticide resistance."
        ],
        "biological": [
            "Release Encarsia formosa or Eretmocerus parasitic wasps against whitefly nymphs.",
            "Spray Beauveria bassiana or neem oil (Azadirachtin 10,000 ppm) @ 2 ml/L."
        ],
        "prevention": [
            "Plant TYLCV-resistant hybrid tomato varieties (e.g., US 1140, Tycoon).",
            "Maintain a host-free fallow period or weed barrier around fields."
        ]
    },
    "Tomato___Tomato_mosaic_virus": {
        "cultural": [
            "Immediately pull up and burn mosaic-symptomatic plants showing mottling and leaf distortion.",
            "Wash hands thoroughly with soap or 20% nonfat milk solution before handling plants (especially for tobacco users).",
            "Disinfect pruning tools in 10% trisodium phosphate (TSP) or household bleach."
        ],
        "chemical": [
            "No chemical viricides exist for plant viral infections; focus strictly on sanitation and vector hygiene."
        ],
        "biological": [
            "Apply milk sprays to reduce mechanical transmission during pruning and trellising."
        ],
        "prevention": [
            "Plant ToMV-resistant cultivars (marked Tm-1, Tm-2, or Tm-2^2 on seed packets).",
            "Use certified virus-free seeds and avoid smoking near greenhouse crops."
        ]
    },
    "Tomato___healthy": {
        "cultural": [
            "Maintain consistent drip irrigation to avoid fruit cracking and blossom end rot.",
            "Prune side suckers to maintain single or double leader systems."
        ],
        "chemical": [
            "No chemical fungicides or insecticides required."
        ],
        "biological": [
            "Encourage pollinator bees and predatory insects."
        ],
        "prevention": [
            "Scout crops weekly and maintain weed-free field borders."
        ]
    },

    # ------------------ REGIONAL MULTI-CROP MODEL: PADDY (10 CLASSES) ------------------
    "Paddy___Bacterial_Leaf_Blight": {
        "cultural": [
            "Drain standing field water temporarily during active outbreaks and avoid excess nitrogen top-dressing.",
            "Keep bunds weed-free and avoid clipping seedling tips during transplanting."
        ],
        "chemical": [
            "Consult local KVK/agricultural officer before applying Copper Oxychloride @ 2.5 g/L or approved bactericides strictly as per label."
        ],
        "biological": [
            "Apply Pseudomonas fluorescens foliar spray and enriched soil organic matter."
        ],
        "prevention": [
            "Use tolerant varieties (e.g., Improved Samba Mahsuri) and balanced NPK + potassium nutrition."
        ]
    },
    "Paddy___Bacterial_Leaf_Streak": {
        "cultural": [
            "Avoid water splash/flooding from infected plots into healthy nursery beds and reduce excess nitrogen.",
            "Maintain recommended spacing for canopy drying."
        ],
        "chemical": [
            "Copper-based protective spray per local KVK advisory if lesion spread threatens flag leaf."
        ],
        "biological": [
            "Treat nursery seeds with Pseudomonas fluorescens bio-formulation prior to sowing."
        ],
        "prevention": [
            "Use certified disease-free seed and plough crop residues under after harvest."
        ]
    },
    "Paddy___Bacterial_Panicle_Blight": {
        "cultural": [
            "Avoid moisture stress around panicle initiation and flowering stages.",
            "Remove infected panicle debris after harvest to lower soil carryover."
        ],
        "chemical": [
            "No reliable curative chemical once panicles emerge; verify any preventive seed/boot-stage bactericide with local KVK."
        ],
        "biological": [
            "Seed biopriming with beneficial Bacillus or Pseudomonas strains."
        ],
        "prevention": [
            "Select heat-tolerant varieties and sow clean seed early to avoid peak high-night-temperature heading."
        ]
    },
    "Paddy___Blast": {
        "cultural": [
            "Use locally recommended blast-resistant paddy varieties.",
            "Avoid excessive split or basal application of nitrogenous fertilizers.",
            "Maintain optimal field drainage and avoid dense plant spacing."
        ],
        "chemical": [
            "Apply Tricyclazole 75% WP @ 0.6 g/L or Carbendazim 50% WP @ 1 g/L at early symptom detection per KVK label.",
            "Follow local university/KVK spray schedules and observe pre-harvest intervals."
        ],
        "biological": [
            "Apply Pseudomonas fluorescens @ 2.5 kg/ha mixed with well-rotted farmyard manure."
        ],
        "prevention": [
            "Treat seeds cleanly before nursery sowing and remove weed hosts from bunds."
        ]
    },
    "Paddy___Brown_Spot": {
        "cultural": [
            "Correct potassium, silicon, and zinc soil deficiencies via soil test-based fertilization.",
            "Avoid water stress and improve poor-draining soils."
        ],
        "chemical": [
            "Spray Mancozeb @ 2 g/L or Propiconazole @ 1 ml/L at tillering/booting only if severe and approved locally."
        ],
        "biological": [
            "Seed treatment with Trichoderma viride or Pseudomonas fluorescens."
        ],
        "prevention": [
            "Use healthy seed and apply balanced nutrition to eliminate crop stress."
        ]
    },
    "Paddy___Dead_Heart": {
        "cultural": [
            "Clip leaf tips bearing stem borer egg masses before transplanting.",
            "Install pheromone traps @ 5/acre and cut infested stubbles close to ground at harvest."
        ],
        "chemical": [
            "Do not use fungicides (this is insect stem borer damage). Consult KVK for threshold-based selective insecticide only above ETL."
        ],
        "biological": [
            "Release Trichogramma japonicum egg cards @ 50,000 eggs/ha weekly during moth activity."
        ],
        "prevention": [
            "Practice synchronized planting and conserve spiders/dragonflies on field bunds."
        ]
    },
    "Paddy___Downy_Mildew": {
        "cultural": [
            "Uproot and destroy infected twisted seedlings showing 'crazy top' or yellowing symptoms early.",
            "Drain stagnant nursery beds."
        ],
        "chemical": [
            "Consult local KVK for oomycete-targeted seed dressing (e.g., Metalaxyl) in endemic pockets."
        ],
        "biological": [
            "Enrich nursery beds with Trichoderma-compost to build vigorous early roots."
        ],
        "prevention": [
            "Ensure well-drained raised nursery beds and clean seed."
        ]
    },
    "Paddy___Hispa": {
        "cultural": [
            "Sweep and destroy adult beetles with hand nets in small nurseries; clip affected leaf tips containing grubs.",
            "Avoid excessive nitrogen which creates soft, attractive leaves."
        ],
        "chemical": [
            "Do not use fungicides (this is beetle pest scraping). Spray Neem or KVK-recommended selective control only above threshold."
        ],
        "biological": [
            "Apply neem oil (Azadirachtin) @ 3 ml/L and conserve larval parasitoids."
        ],
        "prevention": [
            "Clear grassy weeds around field bunds where hispa beetles shelter between crops."
        ]
    },
    "Paddy___Healthy": {
        "cultural": [
            "Maintain shallow flooding or alternate wetting and drying (AWD) as recommended for stage.",
            "Apply split nitrogen based on Leaf Color Chart (LCC) readings."
        ],
        "chemical": ["No chemical pesticide or fungicide needed."],
        "biological": ["Conserve natural predators such as spiders, mirid bugs, and dragonflies."],
        "prevention": ["Scout weekly for blast, brown spot, or stem borer egg masses."]
    },
    "Paddy___Tungro": {
        "cultural": [
            "Rogue out stunted orange-yellow tungro hills immediately and bury them in puddle soil.",
            "Control green leafhopper vectors in neighboring weed hosts."
        ],
        "chemical": [
            "No chemical cures rice tungro virus; manage green leafhopper vectors only per KVK thresholds."
        ],
        "biological": [
            "Use neem-based sprays and light/sticky traps to monitor leafhoppers."
        ],
        "prevention": [
            "Grow tungro-tolerant varieties and follow synchronous fallow/planting across the village."
        ]
    },

    # ------------------ REGIONAL MULTI-CROP MODEL: COCONUT (5 CLASSES) ------------------
    "Coconut___Bud_Root_Dropping": {
        "cultural": [
            "Improve basin drainage immediately and apply balanced NPK + Potash + Borax nutrition.",
            "Clean dried spathes and decaying debris from the palm crown."
        ],
        "chemical": [
            "Apply 1% Bordeaux mixture drench around crown heart per CPCRI/KVK guidance if secondary fungal rot is present."
        ],
        "biological": [
            "Incorporate Trichoderma viride enriched neem cake & organic manure in palm basins."
        ],
        "prevention": [
            "Avoid root waterlogging during monsoon and supplement micronutrients yearly."
        ]
    },
    "Coconut___Bud_Rot": {
        "cultural": [
            "If caught early, carefully remove all rotting inner spindle tissue and dress the wound cleanly.",
            "Destroy severely dead crowns with central spindle collapse so Phytophthora spores do not spread."
        ],
        "chemical": [
            "Apply Copper Oxychloride @ 3 g/L paste/drench or 1% Bordeaux mixture to cleaned bud area and protect with polythene rain cap."
        ],
        "biological": [
            "Place Trichoderma coir-pith cake in inner leaf axils prophylactically before monsoon."
        ],
        "prevention": [
            "Give protective pre-monsoon crown sprays to young susceptible palms."
        ]
    },
    "Coconut___Gray_Leaf_Spot": {
        "cultural": [
            "Prune and safely burn heavily diseased lower senescent fronds.",
            "Apply balanced NPK nutrition supplemented with potassium and magnesium to strengthen palm resistance.",
            "Ensure proper plantation drainage to reduce ambient canopy humidity."
        ],
        "chemical": [
            "Spray crowns with 1% Bordeaux mixture or Mancozeb @ 2 g/L during pre-monsoon and post-monsoon."
        ],
        "biological": [
            "Soil application of Trichoderma viride enriched organic compost around root basins."
        ],
        "prevention": [
            "Maintain recommended palm spacing (7.5m x 7.5m) for adequate sunlight penetration."
        ]
    },
    "Coconut___Leaf_Rot": {
        "cultural": [
            "Cut and burn rotting portions of emerging spindle leaves carefully.",
            "Supplement potash and organic matter to help palms recover."
        ],
        "chemical": [
            "Pour Copper Oxychloride @ 3 g/L or Mancozeb @ 3 g/L (300 ml solution/palm) into the spear leaf axil per CPCRI guidance."
        ],
        "biological": [
            "Apply Pseudomonas fluorescens or Bacillus subtilis talc formulation in crown leaf axils."
        ],
        "prevention": [
            "Inspect young palms quarterly during monsoon and high humidity."
        ]
    },
    "Coconut___Stem_Bleeding": {
        "cultural": [
            "Chisel out all discolored, oozing bark tissue down to healthy wood and burn the scrapings.",
            "Provide irrigation during dry summer months and improve drainage in wet months."
        ],
        "chemical": [
            "Paint dressed trunk wounds with Tridemorph / Hexaconazole / Bordeaux paste after chiseling, then seal with hot coal tar after drying."
        ],
        "biological": [
            "Apply 5 kg neem cake enriched with Trichoderma harzianum around the root basin."
        ],
        "prevention": [
            "Avoid mechanical cuts or plow injuries on the coconut trunk base."
        ]
    },

    # ------------------ REGIONAL MULTI-CROP MODEL: ARECANUT (9 CLASSES) ------------------
    "Arecanut___Bud_Borer": {
        "cultural": [
            "Clean palm crowns and remove frass/webbing or damaged emerging spindle shoots.",
            "Avoid dense shade and excess undergrowth around young palms."
        ],
        "chemical": [
            "Do not use fungicides (this is insect borer damage). Consult local KVK for targeted crown treatment only when live borers persist."
        ],
        "biological": [
            "Spray neem oil emulsion or place neem cake + sand mixture in leaf axils prophylactically."
        ],
        "prevention": [
            "Inspect crown spindles monthly after rains for fresh bore holes."
        ]
    },
    "Arecanut___Healthy_Foot": {
        "cultural": ["Maintain mulched, well-drained palm basins free of standing water."],
        "chemical": ["No chemical treatment required."],
        "biological": ["Apply compost enriched with Trichoderma viride annually."],
        "prevention": ["Avoid deep soil digging cuts around collar roots."]
    },
    "Arecanut___Healthy_Leaf": {
        "cultural": ["Continue balanced NPK + micronutrient basin nutrition and clean drainage."],
        "chemical": ["No chemical treatment required."],
        "biological": ["Maintain organic mulch and beneficial soil microbes."],
        "prevention": ["Inspect fronds seasonally for yellowing or leaf spots."]
    },
    "Arecanut___Healthy_Nut": {
        "cultural": ["Harvest mature bunches timely and keep crowns clean before monsoon."],
        "chemical": ["No chemical treatment required."],
        "biological": ["Maintain beneficial soil biology in garden basins."],
        "prevention": ["Give prophylactic pre-monsoon crown care in heavy rainfall belts."]
    },
    "Arecanut___Healthy_Trunk": {
        "cultural": ["Protect trunks from direct harsh afternoon sun scorch in young gardens."],
        "chemical": ["No chemical treatment required."],
        "biological": ["Apply neem-cake organic basin manure regularly."],
        "prevention": ["Avoid mechanical wounding of bark during weed slashing."]
    },
    "Arecanut___Mahali_Koleroga": {
        "cultural": [
            "Collect and destroy fallen infected nuts and dry bunches from palm crowns.",
            "Ensure proper drainage channels in plantations before monsoon onset.",
            "Cover bunches with polythene covers before heavy monsoon rains."
        ],
        "chemical": [
            "Spray 1% Bordeaux mixture proactively before South-West monsoon onset.",
            "Apply a second spray of 1% Bordeaux mixture or Copper Oxychloride @ 3 g/L after 40–45 days if rains continue."
        ],
        "biological": [
            "Apply Trichoderma-enriched organic cakes around the palm base at monsoon onset."
        ],
        "prevention": [
            "Clean and sanitize crowns before monsoon arrival and dispose of rotting fruit clusters."
        ]
    },
    "Arecanut___Stem_Cracking": {
        "cultural": [
            "Prevent rapid wet-to-dry soil moisture swings; provide steady summer irrigation and mulching.",
            "Avoid excess lime or erratic fertilizer dumping near the trunk."
        ],
        "chemical": [
            "Brush cleaned split surfaces with 1% Bordeaux paste to prevent secondary fungal/borer entry."
        ],
        "biological": [
            "Apply farmyard manure + Trichoderma + green leaf mulch around the basin."
        ],
        "prevention": [
            "Protect South-West exposed trunks of young palms with dried leaf sheaths against sunscald."
        ]
    },
    "Arecanut___Stem_Bleeding": {
        "cultural": [
            "Chisel out blackened bleeding bark tissue carefully down to healthy wood and destroy scrapings.",
            "Cut drainage trenches if water stagnates near the root collar."
        ],
        "chemical": [
            "Dress chiseled trunk lesions with Bordeaux paste or systemic fungicide swab per CPCRI/KVK advisory."
        ],
        "biological": [
            "Apply neem cake + Trichoderma harzianum around the palm basin."
        ],
        "prevention": [
            "Avoid wounding the trunk during intercultural operations and maintain steady nutrition."
        ]
    },
    "Arecanut___Yellow_Leaf_Disease": {
        "cultural": [
            "Provide balanced NPK + Magnesium Sulphate + Zinc/Boron micronutrients and thorough basin drainage.",
            "Remove severely unproductive diseased palms in advanced stages to protect garden vigor."
        ],
        "chemical": [
            "No chemical cures phytoplasma-linked Yellow Leaf Disease directly; manage sucking vectors and soil deficiencies per KVK."
        ],
        "biological": [
            "Apply 10–15 kg organic compost + neem cake + Trichoderma and plant green manure cover crops."
        ],
        "prevention": [
            "Plant tolerant varieties where advised and source seedlings strictly from disease-free gardens."
        ]
    }
}

SIMPLE_CONDITION_INFO = {
    "Paddy_Blast": (
        "Fungal",
        "A fast-spreading fungal disease that creates diamond-shaped spots on rice leaves and can dry out stems and grain heads if not treated early."
    ),
    "Coconut_Gray_Leaf_Spot": (
        "Fungal",
        "A leaf fungus that starts as small yellow-brown spots and turns into gray, dried patches on older coconut fronds, weakening palm vigor."
    ),
    "Arecanut_Mahali": (
        "Water Mold (Fungal-like)",
        "A monsoon fruit-and-crown rot that causes water-soaked lesions and heavy premature nut drop during continuous wet weather."
    ),
    "Tomato_Early_Blight": (
        "Fungal",
        "A common fungal infection that forms dark, target-like rings on older lower leaves, slowly yellowing and drying them out."
    ),
    "Apple___Apple_scab": (
        "Fungal",
        "A spring fungal infection causing dark, velvety olive-brown scabs on leaves and fruit, leading to early leaf drop in wet weather."
    ),
    "Apple___Black_rot": (
        "Fungal",
        "A fungal disease that creates 'frog-eye' brown spots on leaves and firm, dark rot on apples, often spreading from dead twigs."
    ),
    "Apple___Cedar_apple_rust": (
        "Fungal",
        "A fungal rust passed between juniper/cedar trees and apples, producing bright yellow-orange spots on upper leaf surfaces."
    ),
    "Apple___healthy": (
        "Healthy",
        "Your apple leaf looks healthy with normal green color and no visible spots, mold, or pest damage."
    ),
    "Blueberry___healthy": (
        "Healthy",
        "Your blueberry leaf looks healthy and vibrant with no visible signs of disease or stress."
    ),
    "Cherry_(including_sour)___Powdery_mildew": (
        "Fungal",
        "A surface fungus that coats young cherry leaves in a white, powdery dust, causing leaves to curl upward and stunt new shoots."
    ),
    "Cherry_(including_sour)___healthy": (
        "Healthy",
        "Your cherry leaf looks healthy with clean foliage and no visible signs of mildew or leaf spot."
    ),
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot": (
        "Fungal",
        "A warm-humidity fungus that forms narrow, rectangular gray-tan streaks between leaf veins, reducing sunlight capture and grain fill."
    ),
    "Corn_(maize)___Common_rust_": (
        "Fungal",
        "A wind-borne fungal disease producing small, cinnamon-brown raised blisters on both sides of corn leaves."
    ),
    "Corn_(maize)___Northern_Leaf_Blight": (
        "Fungal",
        "A fungal blight that causes long, cigar-shaped gray-green lesions on corn leaves, which can dry out foliage quickly in damp weather."
    ),
    "Corn_(maize)___healthy": (
        "Healthy",
        "Your corn leaf looks healthy with even green coloration and no visible blight or rust pustules."
    ),
    "Grape___Black_rot": (
        "Fungal",
        "A serious grape fungus causing tan leaf spots with dark borders and black, shriveled 'mummy' berries if left unchecked."
    ),
    "Grape___Esca_(Black_Measles)": (
        "Fungal",
        "A chronic wood-trunk fungal complex that creates 'tiger-stripe' yellowing and reddish-brown blotches between grape leaf veins."
    ),
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)": (
        "Fungal",
        "A late-season fungal spot causing irregular dark brown patches on grape leaves that can lead to early defoliation."
    ),
    "Grape___healthy": (
        "Healthy",
        "Your grape leaf appears healthy and vigorous with no visible fungal spots or vine disease symptoms."
    ),
    "Orange___Haunglongbing_(Citrus_greening)": (
        "Bacterial",
        "A severe bacterial disease spread by tiny citrus psyllid insects, causing blotchy uneven leaf yellowing and misshapen bitter fruit."
    ),
    "Peach___Bacterial_spot": (
        "Bacterial",
        "A bacterial infection that leaves small purple-black spots on peach leaves that often drop out, leaving tiny 'shot-holes'."
    ),
    "Peach___healthy": (
        "Healthy",
        "Your peach leaf looks healthy with smooth foliage and no bacterial spots or leaf curl."
    ),
    "Pepper,_bell___Bacterial_spot": (
        "Bacterial",
        "A common bacterial disease causing water-soaked, dark brown spots on bell pepper leaves that turn yellow and drop early."
    ),
    "Pepper,_bell___healthy": (
        "Healthy",
        "Your bell pepper leaf looks healthy and clean with no signs of bacterial spots or wilt."
    ),
    "Potato___Early_blight": (
        "Fungal",
        "A fungal leaf spot that starts on older potato leaves as dark brown rings ('bullseye' pattern) and gradually reduces tuber yield."
    ),
    "Potato___Late_blight": (
        "Water Mold (Oomycete)",
        "A fast-moving, destructive water-mold disease causing dark water-soaked patches with white fuzz underneath in cool, wet weather—act quickly."
    ),
    "Potato___healthy": (
        "Healthy",
        "Your potato leaf appears healthy with strong green tissue and no signs of early or late blight."
    ),
    "Raspberry___healthy": (
        "Healthy",
        "Your raspberry leaf looks healthy with clean green foliage and no visible rust or viral mottling."
    ),
    "Soybean___healthy": (
        "Healthy",
        "Your soybean leaf looks healthy and well-nourished with no visible leaf spots or pest injury."
    ),
    "Squash___Powdery_mildew": (
        "Fungal",
        "A fast-spreading surface fungus that looks like white talcum powder dusted over squash leaves, slowly drying them out."
    ),
    "Strawberry___Leaf_scorch": (
        "Fungal",
        "A fungal disease causing many small dark purple spots that merge together, making strawberry leaves look scorched and brown at the edges."
    ),
    "Strawberry___healthy": (
        "Healthy",
        "Your strawberry leaf looks healthy and clean with no leaf scorch or fungal spotting."
    ),
    "Tomato___Bacterial_spot": (
        "Bacterial",
        "A bacterial infection spread by splashing rain or wet handling, causing small greasy dark spots with yellow halos on tomato leaves."
    ),
    "Tomato___Early_blight": (
        "Fungal",
        "A very common fungal disease forming dark concentric 'bullseye' rings on lower tomato leaves, causing yellowing and leaf drop."
    ),
    "Tomato___Late_blight": (
        "Water Mold (Oomycete)",
        "An aggressive, fast-spreading disease that makes large dark water-soaked blotches on leaves and stems during cool, damp weather—treat immediately."
    ),
    "Tomato___Leaf_Mold": (
        "Fungal",
        "A humid-greenhouse fungus causing pale yellow patches on top of tomato leaves and olive-green fuzzy mold on the underside."
    ),
    "Tomato___Septoria_leaf_spot": (
        "Fungal",
        "A fungal spot disease starting on lower leaves as tiny circular spots with gray centers and dark edges, moving upward in wet weather."
    ),
    "Tomato___Spider_mites Two-spotted_spider_mite": (
        "Pest / Mite",
        "Tiny sap-sucking mites (not a fungus) that leave fine yellow speckling and delicate silk webbing on the undersides of leaves in hot, dry weather."
    ),
    "Tomato___Target_Spot": (
        "Fungal",
        "A warm-weather fungal disease causing brown target-like spots that can spread from leaves onto tomato stems and fruit."
    ),
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": (
        "Viral",
        "A virus carried by whiteflies that causes young tomato leaves to curl upward, turn yellow at the edges, and stunt plant growth."
    ),
    "Tomato___Tomato_mosaic_virus": (
        "Viral",
        "A highly contagious plant virus spread by hands and tools, causing light-and-dark green mottled patterns and curled or narrow leaves."
    ),
    "Tomato___healthy": (
        "Healthy",
        "Your tomato leaf looks healthy with normal green color and no visible signs of blight, mold, virus, or mites."
    ),
    "Paddy___Bacterial_Leaf_Blight": (
        "Bacterial",
        "A wet-weather bacterial rice disease forming yellow-white wavy stripes along leaf margins that quickly dry into straw-colored streaks."
    ),
    "Paddy___Bacterial_Leaf_Streak": (
        "Bacterial",
        "A bacterial rice infection producing narrow, translucent water-soaked streaks between leaf veins with tiny yellow bacterial beads in humid mornings."
    ),
    "Paddy___Bacterial_Panicle_Blight": (
        "Bacterial",
        "A warm-night bacterial blight causing discolored, unfilled or rotting rice spikelets and upright sterile panicles."
    ),
    "Paddy___Blast": (
        "Fungal",
        "A fast-spreading fungal disease creating diamond-shaped spots on rice leaves that can dry stems and neck nodes if untreated."
    ),
    "Paddy___Brown_Spot": (
        "Fungal",
        "A fungal leaf spot common in nutrient-stressed rice fields, creating oval dark-brown spots with yellow halos."
    ),
    "Paddy___Dead_Heart": (
        "Pest / Mite",
        "Insect stem-borer feeding inside the rice tiller causes the central unfurled shoot ('dead heart') to dry up and pull out easily."
    ),
    "Paddy___Downy_Mildew": (
        "Water Mold (Oomycete)",
        "A nursery water-mold infection causing yellow chlorotic mottling, stunted growth, and twisted leaves in poorly drained beds."
    ),
    "Paddy___Hispa": (
        "Pest / Mite",
        "Spiny rice hispa beetles scrape green tissue from leaves, leaving parallel white papery streaks on the blade."
    ),
    "Paddy___Healthy": (
        "Healthy",
        "Your paddy leaf looks healthy and uniformly green with no visible blast, bacterial streaks, or pest scraping."
    ),
    "Paddy___Tungro": (
        "Viral",
        "A leafhopper-borne viral disease turning rice leaves bright yellow-orange from tip downward with stunted tillering."
    ),
    "Coconut___Bud_Root_Dropping": (
        "Fungal",
        "A crown and nutrition-linked palm disorder causing drooping lower fronds, weak root anchorage, and bud stress."
    ),
    "Coconut___Bud_Rot": (
        "Water Mold (Oomycete)",
        "A severe monsoon oomycete rot of the coconut central heart/spindle leaf that can kill the palm if not treated early."
    ),
    "Coconut___Gray_Leaf_Spot": (
        "Fungal",
        "A fungal frond disease starting as tiny yellow-brown flecks that expand into grayish dried patches on older coconut leaves."
    ),
    "Coconut___Leaf_Rot": (
        "Fungal",
        "A fungal rot attacking emerging tender coconut spear leaves, leaving blackened necrotic ragged tips as fronds open."
    ),
    "Coconut___Stem_Bleeding": (
        "Fungal",
        "A trunk fungal infection causing dark reddish-brown gummy liquid to ooze from vertical cracks in the coconut stem."
    ),
    "Arecanut___Bud_Borer": (
        "Pest / Mite",
        "An insect pest whose larvae tunnel into tender arecanut crown shoots, leaving frass and dead central spindles."
    ),
    "Arecanut___Healthy_Foot": (
        "Healthy",
        "The visible arecanut palm foot/root-collar region appears healthy without rot lesions or basal oozing."
    ),
    "Arecanut___Healthy_Leaf": (
        "Healthy",
        "Your arecanut palm leaf appears clean and green without yellow leaf disease or blight spotting."
    ),
    "Arecanut___Healthy_Nut": (
        "Healthy",
        "The visible arecanut nut bunch appears healthy without water-soaked Mahali rot lesions."
    ),
    "Arecanut___Healthy_Trunk": (
        "Healthy",
        "The visible arecanut palm trunk bark appears intact and healthy without stem bleeding or deep cracking."
    ),
    "Arecanut___Mahali_Koleroga": (
        "Water Mold (Oomycete)",
        "A destructive monsoon fruit rot causing dark water-soaked patches on arecanut nuts and heavy premature nut drop."
    ),
    "Arecanut___Stem_Cracking": (
        "Fungal",
        "Deep vertical splits on the arecanut stem—often triggered by moisture swings and sunscald—allowing secondary stem rot."
    ),
    "Arecanut___Stem_Bleeding": (
        "Fungal",
        "A fungal trunk rot producing dark, foul-smelling reddish fluid oozing through cracks on the arecanut stem."
    ),
    "Arecanut___Yellow_Leaf_Disease": (
        "Bacterial",
        "A chronic phytoplasma and root-health complex causing progressive yellowing from leaf tips inward and reduced nut size."
    ),
}


LAST_REVIEWED = "2026-12-03"


def get_sources_for_key(key: str) -> list[str]:
    if key.startswith(("Paddy_", "Coconut_", "Arecanut_")):
        return [
            "ICAR – CPCRI / IIOR Crop Protection Compendium",
            "KAU Package of Practices Recommendations",
            "UAS Bangalore / TNAU Agritech Portal",
        ]
    return [
        "ICAR – National Research Centre for Integrated Pest Management (NCIPM)",
        "TNAU Agritech Portal – Crop Protection",
        "Cornell / UC IPM Plant Disease Management Guidelines",
    ]


def main():
    enriched = {}
    for key, record in TREATMENTS_DATA.items():
        if key not in SIMPLE_CONDITION_INFO:
            raise KeyError(f"Missing simple summary for {key}")
        cause, summary = SIMPLE_CONDITION_INFO[key]
        enriched[key] = {
            "cause": cause,
            "summary": summary,
            "sources": get_sources_for_key(key),
            "last_reviewed": LAST_REVIEWED,
            **record,
        }

    print(f"Writing {len(enriched)} treatment records to {TREATMENTS_FILE}...")
    with open(TREATMENTS_FILE, "w", encoding="utf-8") as f:
        json.dump(enriched, f, indent=2, ensure_ascii=False)
    print("Done! treatments.json updated successfully.")

if __name__ == "__main__":
    main()
