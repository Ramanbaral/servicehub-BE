import asyncio
import sys
from decimal import Decimal
from pathlib import Path

# Ensure `app.*` and `scripts.*` imports resolve whether invoked as
# `python scripts/seed_services.py` or `python -m scripts.seed_services`.
BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import func, select

import app.models  # noqa: F401  # Ensure all SQLAlchemy mappers are registered
from app.core.database import SessionLocal, engine
from app.models.service import Service
from app.schemas.service import ServiceCreate
from scripts.seed_admin import ensure_admin

# 10 categories x 10 services = 100 distinct services
SEED_SERVICES: list[tuple[str, str, str, str, int]] = [
    # 1. Cleaning (10)
    (
        "Standard Home Cleaning",
        "Thorough dusting, vacuuming, mopping, and surface sanitizing for living rooms, bedrooms, kitchen, and bathrooms.",
        "Cleaning",
        "79.00",
        120,
    ),
    (
        "Deep Kitchen Degreasing",
        "Intensive degreasing of stovetop, range hood, backsplash, countertops, sink, and exterior cabinet surfaces.",
        "Cleaning",
        "95.00",
        120,
    ),
    (
        "Bathroom Tile & Grout Scrub",
        "Deep descaling and sanitizing of bathroom tiles, grout lines, glass shower doors, fixtures, and vanity.",
        "Cleaning",
        "69.00",
        90,
    ),
    (
        "Move-In / Move-Out Cleaning",
        "End-to-end empty-home sanitization including inside cabinets, closets, baseboards, and appliance exteriors.",
        "Cleaning",
        "189.00",
        240,
    ),
    (
        "Sofa & Upholstery Steam Clean",
        "Hot-water extraction and stain treatment for fabric sofas, sectionals, and upholstered armchairs.",
        "Cleaning",
        "85.00",
        90,
    ),
    (
        "Carpet Shampoo & Extraction",
        "Deep-pile pre-treatment, rotary agitation, and hot-water extraction to remove dirt, allergens, and odors.",
        "Cleaning",
        "110.00",
        120,
    ),
    (
        "Interior & Exterior Window Wash",
        "Streak-free cleaning of interior and exterior glass panes, window tracks, sills, and mesh screens.",
        "Cleaning",
        "89.00",
        90,
    ),
    (
        "Oven & Grill Deep Clean",
        "Non-toxic carbon and baked-on grease removal for oven racks, glass door, cavity, and broiler trays.",
        "Cleaning",
        "65.00",
        75,
    ),
    (
        "Refrigerator Sanitization",
        "Full interior defrosting, shelf and drawer washing, gasket cleaning, and odor neutralization.",
        "Cleaning",
        "55.00",
        60,
    ),
    (
        "Post-Renovation Dust Cleanup",
        "HEPA vacuuming and fine-dust wipe-down of walls, trim, vents, and floors after remodeling work.",
        "Cleaning",
        "210.00",
        240,
    ),
    # 2. Plumbing (10)
    (
        "Leaky Faucet Repair",
        "Diagnostic and replacement of worn cartridges, washers, O-rings, or valve seats on kitchen or bath faucets.",
        "Plumbing",
        "65.00",
        60,
    ),
    (
        "Drain Snaking & Unclogging",
        "Mechanical auger clearing of slow or blocked sink, shower, or tub drains with flow verification.",
        "Plumbing",
        "85.00",
        60,
    ),
    (
        "Toilet Flush & Fill Valve Fix",
        "Replacement of faulty flapper, fill valve, or flush handle assembly and check for tank-to-bowl leaks.",
        "Plumbing",
        "75.00",
        60,
    ),
    (
        "Kitchen Sink & Trap Replacement",
        "Removal of corroded P-trap or basket strainer and installation of leak-tested replacement fittings.",
        "Plumbing",
        "120.00",
        90,
    ),
    (
        "Water Heater Flush & Inspection",
        "Draining sediment from storage water heater tank, anode rod check, and thermostat safety verification.",
        "Plumbing",
        "115.00",
        90,
    ),
    (
        "Garbage Disposal Installation",
        "Mounting and wiring a customer-supplied or standard disposal unit with dishwasher drain hookup.",
        "Plumbing",
        "135.00",
        90,
    ),
    (
        "Showerhead & Mixer Valve Upgrade",
        "Installation of new showerhead or pressure-balanced mixing cartridge with full pressure and seal test.",
        "Plumbing",
        "99.00",
        75,
    ),
    (
        "Sump Pump Check & Maintenance",
        "Cleaning sump pit debris, testing float switch operation, and verifying check-valve discharge flow.",
        "Plumbing",
        "105.00",
        75,
    ),
    (
        "Outdoor Hose Bib Replacement",
        "Replacing dripping or frost-damaged exterior spigot with a frost-free quarter-turn sillcock.",
        "Plumbing",
        "140.00",
        90,
    ),
    (
        "Pipe Leak Patch & Pressure Test",
        "Locating accessible supply pipe pinhole or joint leaks and completing durable compression or solder repair.",
        "Plumbing",
        "150.00",
        90,
    ),
    # 3. Electrical (10)
    (
        "Ceiling Fan Installation",
        "Safe mounting, balancing, and wiring of a standard ceiling fan to an existing fan-rated ceiling box.",
        "Electrical",
        "125.00",
        90,
    ),
    (
        "Smart Light Switch Setup",
        "Replacing a standard wall switch with a smart dimmer or Wi-Fi switch and verifying neutral wiring.",
        "Electrical",
        "79.00",
        60,
    ),
    (
        "GFCI Outlet Replacement",
        "Installing and trip-testing a code-compliant GFCI receptacle in kitchen, bathroom, or outdoor locations.",
        "Electrical",
        "85.00",
        60,
    ),
    (
        "Chandelier & Pendant Mounting",
        "Assembling, hanging, and wiring decorative pendant lights or dining chandeliers up to standard ceiling height.",
        "Electrical",
        "145.00",
        120,
    ),
    (
        "Circuit Breaker Diagnostic",
        "Inspecting frequently tripping breaker circuits, testing load draw, and tightening panel connections.",
        "Electrical",
        "110.00",
        75,
    ),
    (
        "EV Home Charger Wall Mount",
        "Mounting Level 2 EV wall connector and connecting to a dedicated breaker circuit with load testing.",
        "Electrical",
        "320.00",
        180,
    ),
    (
        "Recessed LED Downlight Install",
        "Cutting ceiling openings and wiring energy-efficient wafer LED recessed lights with dimmer check.",
        "Electrical",
        "160.00",
        120,
    ),
    (
        "Whole-Home Surge Protector Fit",
        "Installing a Type 2 surge protection device at the main electrical panel to safeguard appliances.",
        "Electrical",
        "225.00",
        120,
    ),
    (
        "Outdoor Motion Floodlight Setup",
        "Mounting and wiring weatherproof LED security floodlights with motion sensor sensitivity calibration.",
        "Electrical",
        "130.00",
        90,
    ),
    (
        "Doorbell Transformer & Chime Fix",
        "Diagnosing low-voltage doorbell wiring, replacing failed transformer, and verifying smart chime voltage.",
        "Electrical",
        "90.00",
        60,
    ),
    # 4. HVAC (10)
    (
        "AC Seasonal Tune-Up",
        "Cleaning condenser coils, checking refrigerant pressures, clearing condensate drain, and testing airflow.",
        "HVAC",
        "99.00",
        75,
    ),
    (
        "Furnace Safety & Burner Check",
        "Inspecting heat exchanger, cleaning flame sensor and burners, and verifying carbon monoxide safety.",
        "HVAC",
        "105.00",
        75,
    ),
    (
        "Smart Thermostat Installation",
        "Installing and configuring a programmable or Wi-Fi thermostat including C-wire adapter setup if needed.",
        "HVAC",
        "115.00",
        60,
    ),
    (
        "Mini-Split Indoor Unit Deep Clean",
        "Disassembling blower wheel, washing evaporator fins, and flushing drain pan on ductless mini-splits.",
        "HVAC",
        "135.00",
        90,
    ),
    (
        "Air Duct Vent Sanitization",
        "Brushing and vacuuming supply and return registers plus misting antimicrobial duct deodorizer.",
        "HVAC",
        "175.00",
        150,
    ),
    (
        "AC Refrigerant Leak Inspection",
        "Electronic leak detection across evaporator and condenser lines with pressure gauge diagnostics.",
        "HVAC",
        "125.00",
        90,
    ),
    (
        "Blower Motor Capacitor Swap",
        "Testing weak start/run capacitors and replacing failed components to restore HVAC blower startup.",
        "HVAC",
        "130.00",
        60,
    ),
    (
        "Whole-House Humidifier Service",
        "Replacing evaporator pad, flushing water solenoid valve, and calibrating humidistat controls.",
        "HVAC",
        "95.00",
        60,
    ),
    (
        "Dryer Vent Lint Duct Clearing",
        "Rotary-brush cleaning of dryer exhaust duct from laundry hookup to exterior hood to reduce fire risk.",
        "HVAC",
        "110.00",
        75,
    ),
    (
        "Heat Pump Defrost Cycle Check",
        "Testing reversing valve operation, defrost board sensors, and auxiliary heat strip engagement.",
        "HVAC",
        "120.00",
        90,
    ),
    # 5. Appliance Repair (10)
    (
        "Washing Machine Drain & Spin Fix",
        "Troubleshooting drain pump blockages, lid switch faults, and unbalanced spin error codes.",
        "Appliance Repair",
        "95.00",
        75,
    ),
    (
        "Clothes Dryer Heating Element Fix",
        "Testing thermal fuse, high-limit thermostat, and heating coil to restore proper drying heat.",
        "Appliance Repair",
        "110.00",
        75,
    ),
    (
        "Refrigerator Cooling Diagnostic",
        "Inspecting evaporator fan, defrost heater, condenser coils, and compressor relay for temperature issues.",
        "Appliance Repair",
        "105.00",
        75,
    ),
    (
        "Dishwasher Leak & Spray Arm Fix",
        "Checking door gasket, inlet valve, and circulation pump while clearing clogged spray nozzles.",
        "Appliance Repair",
        "95.00",
        60,
    ),
    (
        "Gas Stove Igniter Replacement",
        "Replacing weak spark modules or oven glow-bar igniters and verifying safe burner ignition.",
        "Appliance Repair",
        "115.00",
        75,
    ),
    (
        "Built-In Microwave Magnetron Test",
        "Diagnosing no-heat faults, door interlock switches, and high-voltage diode/capacitor health.",
        "Appliance Repair",
        "89.00",
        60,
    ),
    (
        "Ice Maker Water Line & Valve Fix",
        "Clearing frozen fill tubes and replacing defective ice maker modules or inlet solenoid valves.",
        "Appliance Repair",
        "99.00",
        60,
    ),
    (
        "Range Hood Motor & Fan Service",
        "Cleaning grease-bound blower blades, testing speed switches, and replacing noisy exhaust motors.",
        "Appliance Repair",
        "90.00",
        60,
    ),
    (
        "Wine Cooler Peltier & Seal Check",
        "Testing thermoelectric cooling boards, circulation fans, and magnetic door seals on wine fridges.",
        "Appliance Repair",
        "95.00",
        60,
    ),
    (
        "Espresso Machine Descale & Gasket",
        "Backflushing brew group, replacing group-head gasket, and full thermal boiler descaling.",
        "Appliance Repair",
        "85.00",
        60,
    ),
    # 6. Handyman & Carpentry (10)
    (
        "Flat-Pack Furniture Assembly",
        "Precise assembly and leveling of wardrobes, bookcases, desks, or bed frames with anti-tip anchoring.",
        "Handyman & Carpentry",
        "85.00",
        90,
    ),
    (
        "Interior Door Alignment & Latch",
        "Planing sticking wooden doors, tightening loose hinges, and adjusting strike plates for smooth latching.",
        "Handyman & Carpentry",
        "75.00",
        60,
    ),
    (
        "Drywall Patch & Texture Match",
        "Repairing doorknob holes or small wall cutouts, feathering joint compound, and priming for paint.",
        "Handyman & Carpentry",
        "110.00",
        90,
    ),
    (
        "Floating Shelf & Mirror Hanging",
        "Stud-finding and heavy-duty wall-anchor mounting of floating shelves, framed art, and heavy mirrors.",
        "Handyman & Carpentry",
        "70.00",
        60,
    ),
    (
        "Smart Deadbolt Lock Installation",
        "Mortise alignment and installation of keypad or Wi-Fi smart deadbolts with keyway verification.",
        "Handyman & Carpentry",
        "95.00",
        60,
    ),
    (
        "Cabinet Hinge & Drawer Slide Fix",
        "Replacing soft-close concealed hinges and side-mount drawer runners for smooth kitchen cabinetry.",
        "Handyman & Carpentry",
        "80.00",
        60,
    ),
    (
        "Baseboard & Crown Molding Repair",
        "Miter-cutting, nailing, caulking, and filling nail holes on damaged interior trim sections.",
        "Handyman & Carpentry",
        "120.00",
        90,
    ),
    (
        "Curtain Rod & Blinds Mounting",
        "Laser-leveled bracket installation for window blinds, cellular shades, and heavy drapery rods.",
        "Handyman & Carpentry",
        "75.00",
        60,
    ),
    (
        "Deck Board & Railing Tightening",
        "Replacing split deck planks, securing loose balusters, and driving structural ledger fasteners.",
        "Handyman & Carpentry",
        "150.00",
        120,
    ),
    (
        "Bathroom Grab Bar Installation",
        "Anchored installation of ADA-grade stainless steel safety grab bars into studs or tile backing.",
        "Handyman & Carpentry",
        "90.00",
        60,
    ),
    # 7. Painting & Flooring (10)
    (
        "Single Bedroom Interior Painting",
        "Wall prep, patching nail holes, taping trim, and applying two coats of premium low-VOC latex paint.",
        "Painting & Flooring",
        "240.00",
        240,
    ),
    (
        "Accent Wall Feature Painting",
        "Precision cut-in and two-coat finish on a single statement wall including drop-cloth protection.",
        "Painting & Flooring",
        "130.00",
        120,
    ),
    (
        "Interior Door & Trim Enamel Coat",
        "Light sanding, caulking gaps, and spraying or brushing semi-gloss trim enamel on doors and casings.",
        "Painting & Flooring",
        "145.00",
        120,
    ),
    (
        "Bathroom Ceiling Anti-Mold Paint",
        "Scraping peeling moisture blisters, stain-blocking priming, and applying mildew-resistant ceiling paint.",
        "Painting & Flooring",
        "125.00",
        90,
    ),
    (
        "Kitchen Cabinet Door Refinishing",
        "Degreasing, scuff-sanding, bonding primer application, and durable cabinet urethane finish.",
        "Painting & Flooring",
        "290.00",
        240,
    ),
    (
        "Laminate Plank Gap & Board Fix",
        "Replacing water-swollen or chipped click-lock laminate planks and reseating transition strips.",
        "Painting & Flooring",
        "135.00",
        90,
    ),
    (
        "Grout Sealing & Color Refresh",
        "Applying penetrating clear or tinted grout sealer across bathroom or kitchen tiled floors.",
        "Painting & Flooring",
        "115.00",
        90,
    ),
    (
        "Hardwood Scratch & Buff Touch-Up",
        "Color-matching minor gouges, screening light surface scuffs, and blending satin polyurethane coat.",
        "Painting & Flooring",
        "160.00",
        120,
    ),
    (
        "Silicone Tub & Shower Re-Caulking",
        "Stripping old mildewed caulk, sanitizing joints, and tooling fresh 100% waterproof silicone bead.",
        "Painting & Flooring",
        "79.00",
        60,
    ),
    (
        "Garage Floor Epoxy Touch-Up",
        "Acid-etch prepping chipped concrete spots and patching two-part epoxy coating with anti-slip grit.",
        "Painting & Flooring",
        "185.00",
        150,
    ),
    # 8. Lawn & Garden (10)
    (
        "Lawn Mowing & Edge Trimming",
        "Full yard mowing at seasonal blade height, string-trimming borders, and blowing walkways clean.",
        "Lawn & Garden",
        "55.00",
        60,
    ),
    (
        "Hedge & Shrub Shaping",
        "Precision pruning and shaping of ornamental hedges and bushes with green-waste bagging.",
        "Lawn & Garden",
        "85.00",
        90,
    ),
    (
        "Spring Garden Bed Mulching",
        "Hand-weeding flower beds, edging borders, and spreading fresh hardwood mulch evenly.",
        "Lawn & Garden",
        "140.00",
        120,
    ),
    (
        "Core Lawn Aeration & Overseeding",
        "Mechanical plug aeration to relieve soil compaction followed by high-germination grass overseeding.",
        "Lawn & Garden",
        "165.00",
        120,
    ),
    (
        "Fall Leaf Raking & Haul-Away",
        "Clearing fallen leaves from lawn, gutters-adjacent beds, and patios with eco-friendly disposal.",
        "Lawn & Garden",
        "95.00",
        90,
    ),
    (
        "Sprinkler Head & Zone Calibration",
        "Replacing broken pop-up spray heads, clearing nozzles, and programming irrigation controller schedules.",
        "Lawn & Garden",
        "90.00",
        75,
    ),
    (
        "Pressure Wash Patio & Driveway",
        "Rotary surface-cleaner pressure washing to lift moss, oil stains, and grime from concrete and pavers.",
        "Lawn & Garden",
        "130.00",
        120,
    ),
    (
        "Gutter Debris Clearing & Flush",
        "Removing leaves from roof gutters, flushing downspouts, and inspecting hanger tightness.",
        "Lawn & Garden",
        "120.00",
        90,
    ),
    (
        "Small Tree Branch Pruning",
        "Safe pole-saw trimming of low-hanging or dead limbs up to 15 feet away from roofline and walkways.",
        "Lawn & Garden",
        "145.00",
        120,
    ),
    (
        "Raised Garden Planter Assembly",
        "Leveling ground, assembling cedar or galvanized raised beds, and lining bottom weed barrier.",
        "Lawn & Garden",
        "110.00",
        90,
    ),
    # 9. Pest Control (10)
    (
        "General Perimeter Pest Barrier",
        "Interior baseboard crack-and-crevice treatment and exterior foundation spray against crawling insects.",
        "Pest Control",
        "95.00",
        60,
    ),
    (
        "Ant Colony Bait & Trail Treatment",
        "Targeted non-repellent gel baiting and exterior nest treatment for kitchen and carpenter ants.",
        "Pest Control",
        "85.00",
        60,
    ),
    (
        "Cockroach Gel & IGR Application",
        "Kitchen hinge, under-appliance, and plumbing-void gel baiting paired with insect growth regulator.",
        "Pest Control",
        "105.00",
        75,
    ),
    (
        "Rodent Exclusion & Bait Station",
        "Sealing exterior entry gaps with steel mesh and placing tamper-resistant monitoring stations.",
        "Pest Control",
        "155.00",
        90,
    ),
    (
        "Termite Inspection & Soil Check",
        "Detailed visual and moisture-meter inspection of crawlspaces, sill plates, and foundation perimeter.",
        "Pest Control",
        "110.00",
        75,
    ),
    (
        "Mosquito Yard Mist Treatment",
        "Foliage barrier misting targeting shaded shrubs, deck undersides, and standing-water breeding spots.",
        "Pest Control",
        "90.00",
        60,
    ),
    (
        "Wasp & Hornet Nest Removal",
        "Safe knockdown and removal of active eaves, soffit, or shrub nests with preventive residual spray.",
        "Pest Control",
        "115.00",
        60,
    ),
    (
        "Bed Bug Heat & Steam Inspection",
        "Thorough mattress seam, box spring, and headboard inspection with targeted high-temp steam treatment.",
        "Pest Control",
        "180.00",
        120,
    ),
    (
        "Flea & Tick Carpet Treatment",
        "Pre-vacuum guidance and pet-safe indoor/outdoor adulticide plus growth-regulator treatment.",
        "Pest Control",
        "125.00",
        75,
    ),
    (
        "Spider Web Sweep & Eaves Spray",
        "De-webbing exterior eaves, porch lights, and window frames followed by long-acting arachnid barrier.",
        "Pest Control",
        "80.00",
        60,
    ),
    # 10. IT & Smart Home (10)
    (
        "Home Wi-Fi Mesh Network Setup",
        "Placing mesh nodes for dead-zone elimination, optimizing channels, and securing WPA3 wireless access.",
        "IT & Smart Home",
        "99.00",
        75,
    ),
    (
        "Smart Doorbell Camera Mounting",
        "Drilling masonry or siding mount, connecting chime kit, and configuring motion detection zones.",
        "IT & Smart Home",
        "95.00",
        60,
    ),
    (
        "Home Office Desk Cable Management",
        "Routing power bricks, monitor cables, and USB hubs into under-desk trays and braided sleeves.",
        "IT & Smart Home",
        "75.00",
        60,
    ),
    (
        "Soundbar & Surround Speaker Setup",
        "Mounting wireless rear speakers, connecting eARC HDMI audio, and calibrating room acoustics.",
        "IT & Smart Home",
        "110.00",
        75,
    ),
    (
        "Desktop PC & Laptop Tune-Up",
        "Malware scan, OS updates, startup optimization, thermal dust cleanout, and backup verification.",
        "IT & Smart Home",
        "85.00",
        60,
    ),
    (
        "NAS & Automated Cloud Backup",
        "Configuring local network-attached storage RAID drives with encrypted scheduled cloud sync.",
        "IT & Smart Home",
        "140.00",
        90,
    ),
    (
        "Ethernet Cat6 Wall Jack Drop",
        "Fishing Cat6 cable through interior wall cavity and terminating tested RJ45 keystone wall plates.",
        "IT & Smart Home",
        "155.00",
        120,
    ),
    (
        "Outdoor Security Camera Install",
        "Mounting weatherproof PoE or solar IP camera, aiming field of view, and linking mobile alerts.",
        "IT & Smart Home",
        "130.00",
        90,
    ),
    (
        "Smart Home Hub & Routine Sync",
        "Pairing Zigbee/Matter bulbs, sensors, and voice assistants into unified automation scenes.",
        "IT & Smart Home",
        "95.00",
        75,
    ),
    (
        "Printer & Scanner Wireless Setup",
        "Connecting multifunction printer to home Wi-Fi, installing drivers on household devices, and test print.",
        "IT & Smart Home",
        "60.00",
        45,
    ),
]

assert len(SEED_SERVICES) == 100, f"Expected 100 services, got {len(SEED_SERVICES)}"
assert len({item[0].strip().lower() for item in SEED_SERVICES}) == 100, (
    "Duplicate service names found in SEED_SERVICES"
)


async def seed_services() -> None:
    """Create the admin user (if needed) and seed 100 services under that admin's ID."""
    try:
        async with SessionLocal() as db:
            # 1. Ensure admin exists first and retrieve admin ID
            admin = await ensure_admin(db)

            # 2. Validate every seed payload against ServiceCreate schema
            validated_payloads = [
                ServiceCreate(
                    name=name,
                    description=description,
                    category=category,
                    price=Decimal(price_str),
                    duration_minutes=duration_minutes,
                    is_available=True,
                )
                for name, description, category, price_str, duration_minutes in SEED_SERVICES
            ]

            # 3. Check existing service names (case-insensitive) for idempotency
            existing_names_result = await db.execute(
                select(func.lower(Service.name))
            )
            existing_names = set(existing_names_result.scalars().all())

            new_services: list[Service] = []
            skipped_count = 0

            for payload in validated_payloads:
                if payload.name.lower() in existing_names:
                    skipped_count += 1
                    continue

                new_services.append(
                    Service(
                        created_by=admin.id,
                        name=payload.name,
                        description=payload.description,
                        category=payload.category,
                        price=payload.price,
                        duration_minutes=payload.duration_minutes,
                        is_available=payload.is_available,
                        is_active=True,
                    )
                )
                existing_names.add(payload.name.lower())

            if new_services:
                db.add_all(new_services)
                try:
                    await db.commit()
                except Exception:
                    await db.rollback()
                    raise

            total_services = (
                await db.execute(select(func.count(Service.id)))
            ).scalar_one()
            admin_services = (
                await db.execute(
                    select(func.count(Service.id)).where(
                        Service.created_by == admin.id
                    )
                )
            ).scalar_one()

            print(
                f"Seeding complete for admin id={admin.id} ({admin.email}): "
                f"inserted={len(new_services)}, skipped={skipped_count}, "
                f"admin_services={admin_services}, total_services={total_services}."
            )
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_services())
