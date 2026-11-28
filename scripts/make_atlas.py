"""Prepare this atlas from the six Ana3D GLBs and their manifest (see README)."""

import hashlib
import json
import re
import struct
import sys
from pathlib import Path

import scapula

source = Path(sys.argv[1])
manifest = json.loads((source / "manifest.json").read_text())
out = Path(__file__).resolve().parents[1] / "public/atlas"
out.mkdir(parents=True, exist_ok=True)


def note(name, latin, action, attachments="", parent=""):
    return dict(
        name=name, latin=latin, action=action, attachments=attachments, parent=parent
    )


def table(text):
    return {
        fields[0]: note(*fields[1:])
        for line in text.strip().splitlines()
        if (fields := line.split("|"))
    }


families = table("""
deltoid|Deltoid|Musculus deltoideus|Raises the arm. Its front and back fibres also swing and rotate the arm in opposite directions.|Outer clavicle, acromion and scapular spine to the deltoid tuberosity of the humerus.
biceps|Biceps brachii|Musculus biceps brachii|Bends the elbow and turns the palm upwards.|Two heads on the scapula converge on the radial tuberosity and forearm fascia.
triceps|Triceps brachii|Musculus triceps brachii|Straightens the elbow. Its long head can also move the arm at the shoulder.|Scapula and posterior humerus to the olecranon of the ulna.
pectoralis|Pectoralis major|Musculus pectoralis major|Draws the upper arm across the chest and turns it inwards.|Clavicle, sternum, costal cartilages and abdominal aponeurosis to the lateral lip of the intertubercular groove of the humerus.
trapezius|Trapezius|Musculus trapezius|Positions the shoulder blade and helps rotate it upwards when you reach overhead.|Occiput, nuchal ligament and C7–T12 spinous processes to the lateral clavicle, acromion and scapular spine.
coracoclavicular|Coracoclavicular ligament|Ligamentum coracoclaviculare|Suspends the scapula from the clavicle and helps stabilise the acromioclavicular joint.|Coracoid process to the underside of the lateral clavicle.
subacromial|Subacromial–subdeltoid bursa|Bursa subacromialis et subdeltoidea|Allows the cuff and deltoid to glide against one another as the arm rises.
""")
named = table("""
Clavicular_part_of_deltoid_muscle|Anterior deltoid|Pars clavicularis musculi deltoidei|Lifts the arm forwards and rotates it inwards.|Lateral third of the clavicle to the deltoid tuberosity.|deltoid
Acromial_part_of_deltoid_muscle|Middle deltoid|Pars acromialis musculi deltoidei|Raises the arm out to the side.|Acromion to the deltoid tuberosity.|deltoid
Spinal_part_of_deltoid_muscle|Posterior deltoid|Pars spinalis musculi deltoidei|Moves the arm backwards and rotates it outwards.|Spine of the scapula to the deltoid tuberosity.|deltoid
Long_head_of_biceps_brachii|Long head of biceps|Caput longum musculi bicipitis brachii|Bends the elbow and turns the palm upwards. Its proximal tendon passes over the humeral head.|Supraglenoid tubercle and superior labrum to the radial tuberosity and forearm fascia via the shared distal attachments.|biceps
Short_head_of_biceps_brachii|Short head of biceps|Caput breve musculi bicipitis brachii|Bends the elbow, turns the palm upwards and assists shoulder flexion.|Coracoid process to the radial tuberosity and forearm fascia via the shared distal attachments.|biceps
Long_head_of_triceps_brachii|Long head of triceps|Caput longum musculi tricipitis brachii|Straightens the elbow and helps draw the upper arm backwards and towards the body.|Infraglenoid tubercle of the scapula to the olecranon via the triceps tendon.|triceps
Lateral_head_of_triceps_brachii|Lateral head of triceps|Caput laterale musculi tricipitis brachii|Straightens the elbow, especially against resistance.|Posterior humerus above the radial groove to the olecranon.|triceps
Medial_head_of_triceps_brachii|Medial head of triceps|Caput mediale musculi tricipitis brachii|Supplies elbow extension throughout its range.|Posterior humerus below the radial groove to the olecranon.|triceps
Clavicular_head_of_pectoralis_major_muscle|Clavicular head of pectoralis major|Pars clavicularis musculi pectoralis majoris|Lifts the upper arm forwards and draws it across the chest.|Medial clavicle to the lateral lip of the intertubercular groove.|pectoralis
Sternocostal_head_of_pectoralis_major_muscle|Sternocostal head of pectoralis major|Pars sternocostalis musculi pectoralis majoris|Draws the arm inwards and pulls a raised arm down.|Sternum and upper costal cartilages to the lateral lip of the intertubercular groove.|pectoralis
Abdominal_head_of_pectoralis_major_muscle|Abdominal part of pectoralis major|Pars abdominalis musculi pectoralis majoris|Helps pull a raised arm down and across the body.|External oblique aponeurosis to the lateral lip of the intertubercular groove.|pectoralis
Descending_part_of_Trapezius_muscle|Upper trapezius|Pars descendens musculi trapezii|Elevates the shoulder girdle and assists upward rotation.|Occiput and nuchal ligament to the lateral clavicle.|trapezius
Transverse_part_of_trapezius_muscle|Middle trapezius|Pars transversa musculi trapezii|Draws the shoulder blade towards the spine.|Lower cervical and upper thoracic spinous processes to the acromion and scapular spine.|trapezius
Ascending_part_of_Trapezius_muscle|Lower trapezius|Pars ascendens musculi trapezii|Draws the scapula down and helps rotate its socket upwards.|Lower thoracic spinous processes to the medial end of the scapular spine.|trapezius
Supraspinatus_muscle|Supraspinatus|Musculus supraspinatus|Helps lift the arm out to the side and steadies the humeral head in its socket.|Supraspinous fossa of the scapula to the superior facet of the greater tubercle.
Infraspinatus_muscle|Infraspinatus|Musculus infraspinatus|Turns the upper arm outwards and steadies the shoulder joint.|Infraspinous fossa to the middle facet of the greater tubercle of the humerus.
Teres_minor_muscle|Teres minor|Musculus teres minor|Turns the upper arm outwards and helps centre the humeral head.|Lateral border of the scapula to the inferior facet of the greater tubercle.
Subscapularis_muscle|Subscapularis|Musculus subscapularis|Turns the upper arm inwards and steadies the humeral head.|Subscapular fossa on the rib-facing scapula to the lesser tubercle of the humerus.
Teres_major_muscle|Teres major|Musculus teres major|Draws the arm back, inwards and towards the body.|Inferior angle of the scapula to the medial lip of the intertubercular groove.
Brachialis_muscle|Brachialis|Musculus brachialis|Bends the elbow with the palm facing either up or down.|Distal anterior humerus to the coronoid process and tuberosity of the ulna.
Coracobrachialis_muscle|Coracobrachialis|Musculus coracobrachialis|Moves the upper arm forwards and towards the body.|Coracoid process to the medial shaft of the humerus.
Pectoralis_minor_muscle|Pectoralis minor|Musculus pectoralis minor|Draws the scapula forwards and downwards against the chest.|Ribs 3–5 to the coracoid process.
Latissimus_dorsi|Latissimus dorsi|Musculus latissimus dorsi|Pulls a raised arm down and back and turns it inwards.|Lower thoracic spine, thoracolumbar fascia, iliac crest and lower ribs to the floor of the intertubercular groove.
Rhomboid_major_muscle|Rhomboid major|Musculus rhomboideus major|Draws the scapula towards the spine and rotates its socket downwards.|T2–T5 spinous processes to the medial scapular border below the scapular spine.
Rhomboid_minor_muscle|Rhomboid minor|Musculus rhomboideus minor|Retracts the scapula and supports its medial border.|Nuchal ligament and C7–T1 spinous processes to the root of the scapular spine.
Levator_scapulae|Levator scapulae|Musculus levator scapulae|Elevates the scapula and turns its socket downwards.|C1–C4 transverse processes to the upper medial border of the scapula.
Serratus_anterior_muscle|Serratus anterior|Musculus serratus anterior|Slides the scapula forwards around the ribs and rotates it upwards during an overhead reach.|Upper eight or nine ribs to the rib-facing surface of the medial scapular border.
Subclavius_muscle|Subclavius|Musculus subclavius|Anchors and gently depresses the clavicle.|First rib and its costal cartilage to the underside of the clavicle.
Anconeus_muscle|Anconeus|Musculus anconeus|Helps the triceps straighten and stabilise the elbow.|Lateral epicondyle of the humerus to the olecranon and adjacent proximal ulna.
Common_tendon_of_biceps_brachii|Distal biceps tendon|Tendo musculi bicipitis brachii|Transfers biceps force to the radius to bend the elbow and turn the palm upwards.|Biceps brachii to the radial tuberosity.
Common_tendon_of_triceps_brachii|Common triceps tendon|Tendo musculi tricipitis brachii|Transmits the pull of the three triceps heads to extend the elbow.|Triceps brachii to the olecranon of the ulna.
Bicipital_aponeurosis|Bicipital aponeurosis|Aponeurosis musculi bicipitis brachii|Spreads some of the biceps pull into the forearm fascia.|Distal biceps to the deep fascia of the medial forearm.
Humerus|Humerus|Humerus|Forms the ball of the shoulder and the upper side of the elbow, acting as a lever for the arm muscles.
Clavicle|Clavicle|Clavicula|Braces the shoulder away from the chest and transfers forces from the arm towards the sternum.
Scapula|Scapula|Scapula|Carries the shoulder socket and moves over the rib cage to orient the arm.
Radius|Radius|Radius|Rotates around the ulna to turn the palm and transfers loads from the wrist towards the elbow.
Ulna|Ulna|Ulna|Forms the main elbow hinge. Its olecranon gives the triceps leverage.
Body_of_sternum|Body of sternum|Corpus sterni|Forms the central breastbone and supports the costal cartilages.
Manubrium_of_sternum|Manubrium|Manubrium sterni|Connects the clavicles and upper ribs to the sternum.
Xiphoid_process|Xiphoid process|Processus xiphoideus|Provides attachment for the diaphragm and abdominal wall at the lower tip of the sternum.
""")
families.update(
    table("""
pronator-teres|Pronator teres|Musculus pronator teres|Turns the forearm palm down and assists elbow flexion.|Medial epicondyle of the humerus and coronoid process of the ulna to the outer surface of the mid-radius.
flexor-digitorum-superficialis|Flexor digitorum superficialis|Musculus flexor digitorum superficialis|Bends the middle joints of the four fingers and assists bending at the knuckles and wrist.|Medial epicondyle, coronoid process and anterior radius to the middle phalanges of digits 2–5.
flexor-carpi-ulnaris|Flexor carpi ulnaris|Musculus flexor carpi ulnaris|Bends the wrist and draws the hand towards the little-finger side.|Medial epicondyle and upper ulna to the pisiform, with ligamentous continuations to the hook of hamate and fifth metacarpal.
extensor-carpi-ulnaris|Extensor carpi ulnaris|Musculus extensor carpi ulnaris|Straightens the wrist and draws the hand towards the little-finger side.|Lateral epicondyle and posterior ulna to the base of the fifth metacarpal.
""")
)
named.update(
    table("""
Brachioradialis_muscle|Brachioradialis|Musculus brachioradialis|Bends the elbow, particularly with the thumb pointing up.|Lateral supracondylar ridge of the humerus to the distal radius, just above its styloid process.
Humeral_head_of_pronator_teres|Humeral head of pronator teres|Caput humerale musculi pronatoris teretis|Works with the ulnar head to turn the palm down.|Medial epicondyle of the humerus to the lateral surface of the mid-radius.|pronator-teres
Ulnar_head_of_pronator_teres|Ulnar head of pronator teres|Caput ulnare musculi pronatoris teretis|Works with the humeral head to turn the palm down.|Coronoid process of the ulna to the lateral surface of the mid-radius.|pronator-teres
Pronator_quadratus|Pronator quadratus|Musculus pronator quadratus|Turns the forearm palm down and holds the distal radius and ulna together during rotation.|Front of the distal ulna to the front of the distal radius.
Supinator|Supinator|Musculus supinator|Turns the forearm palm up by rotating the radius.|Lateral epicondyle, nearby elbow ligaments and the supinator crest of the ulna to the proximal radius.
Flexor_carpi_radialis|Flexor carpi radialis|Musculus flexor carpi radialis|Bends the wrist and draws the hand towards the thumb side.|Medial epicondyle to the base of the second metacarpal, often with a slip to the third.
Palmaris_longus_muscle|Palmaris longus|Musculus palmaris longus|Tenses the palmar fascia and weakly bends the wrist.|Medial epicondyle to the flexor retinaculum and palmar aponeurosis.
Humeral_head_of_flexor_carpi_ulnaris|Humeral head of flexor carpi ulnaris|Caput humerale musculi flexoris carpi ulnaris|Works with the ulnar head to bend the wrist and draw it towards the little finger.|Medial epicondyle to the pisiform via the shared tendon.|flexor-carpi-ulnaris
Ulnar_head_of_flexor_carpi_ulnaris|Ulnar head of flexor carpi ulnaris|Caput ulnare musculi flexoris carpi ulnaris|Works with the humeral head to bend the wrist and draw it towards the little finger.|Olecranon and posterior border of the ulna to the pisiform via the shared tendon.|flexor-carpi-ulnaris
Flexor_digitorum_superficialis_humero-ulnar_head|Humeroulnar head of flexor digitorum superficialis|Caput humeroulnare musculi flexoris digitorum superficialis|Helps bend the middle joints of the four fingers.|Medial epicondyle and coronoid process to the sides of the middle phalanges of digits 2–5 via the muscle's tendons.|flexor-digitorum-superficialis
Flexor_digitorum_superficialis_radial_head|Radial head of flexor digitorum superficialis|Caput radiale musculi flexoris digitorum superficialis|Helps bend the middle joints of the four fingers.|Anterior radius to the sides of the middle phalanges of digits 2–5 via the muscle's tendons.|flexor-digitorum-superficialis
Flexor_digitorum_profundus|Flexor digitorum profundus|Musculus flexor digitorum profundus|Bends the fingertips at their end joints, as when gripping an object.|Anterior and medial ulna and adjoining interosseous membrane to the bases of the distal phalanges of digits 2–5.
Flexor_pollicis_longus|Flexor pollicis longus|Musculus flexor pollicis longus|Bends the tip of the thumb.|Anterior radius and adjoining interosseous membrane to the base of the distal phalanx of the thumb.
Extensor_carpi_radialis_longus|Extensor carpi radialis longus|Musculus extensor carpi radialis longus|Straightens the wrist and draws the hand towards the thumb side.|Lateral supracondylar ridge to the back of the base of the second metacarpal.
Extensor_carpi_radialis_brevis|Extensor carpi radialis brevis|Musculus extensor carpi radialis brevis|Straightens and steadies the wrist during gripping.|Lateral epicondyle to the back of the base of the third metacarpal.
Extensor_digitorum|Extensor digitorum|Musculus extensor digitorum|Straightens the four fingers through their extensor expansions and assists wrist extension.|Lateral epicondyle to the extensor expansions on the backs of digits 2–5.
Extensor_digiti_minimi|Extensor digiti minimi|Musculus extensor digiti minimi|Helps straighten the little finger independently.|Common extensor origin on the lateral epicondyle to the little finger's extensor expansion.
Humeral_head_of_extensor_carpi_ulnaris|Humeral head of extensor carpi ulnaris|Caput humerale musculi extensoris carpi ulnaris|Works with the ulnar head to straighten the wrist and draw it towards the little finger.|Lateral epicondyle to the base of the fifth metacarpal via the shared tendon.|extensor-carpi-ulnaris
Ulnar_head_of_extensor_carpi_ulnaris|Ulnar head of extensor carpi ulnaris|Caput ulnare musculi extensoris carpi ulnaris|Works with the humeral head to straighten the wrist and draw it towards the little finger.|Posterior ulna to the base of the fifth metacarpal via the shared tendon.|extensor-carpi-ulnaris
Abductor_pollicis_longus|Abductor pollicis longus|Musculus abductor pollicis longus|Draws the thumb away from the hand at the base of the thumb.|Back of the radius, ulna and adjoining interosseous membrane to the base of the first metacarpal.
Extensor_pollicis_brevis|Extensor pollicis brevis|Musculus extensor pollicis brevis|Straightens the thumb at its knuckle.|Posterior radius and adjoining interosseous membrane to the base of the thumb's proximal phalanx.
Extensor_pollicis_longus|Extensor pollicis longus|Musculus extensor pollicis longus|Straightens the tip of the thumb.|Posterior ulna and adjoining interosseous membrane to the base of the thumb's distal phalanx.
Extensor_indicis|Extensor indicis|Musculus extensor indicis|Helps straighten the index finger independently.|Distal posterior ulna and adjoining interosseous membrane to the index finger's extensor expansion.
Common_tendon_of_flexor_carpi_ulnaris|Flexor carpi ulnaris tendon|Tendo musculi flexoris carpi ulnaris|Transmits the pull of the two muscle heads to the wrist.|Flexor carpi ulnaris to the pisiform.
Common_tendon_of_extensor_carpi_ulnaris|Extensor carpi ulnaris tendon|Tendo musculi extensoris carpi ulnaris|Transmits the pull of the two muscle heads to the little-finger side of the hand.|Extensor carpi ulnaris to the base of the fifth metacarpal.
""")
)
named.update(
    table("""
Acromioclavicular_capsule|Acromioclavicular joint capsule|Capsula articularis articulationis acromioclavicularis|Encloses the small joint that allows the scapula to adjust relative to the clavicle.|Articular margins of the acromion and outer clavicle.
Acromioclavicular_disc|Acromioclavicular disc|Discus articularis acromioclavicularis|Fibrocartilage that helps distribute load at the outer end of the clavicle.|Within the acromioclavicular joint capsule.
Acromioclavicular_ligament|Acromioclavicular ligament|Ligamentum acromioclaviculare|Reinforces the upper capsule and limits sliding between clavicle and acromion.|Acromion to the lateral clavicle.
Anterior_sternoclavicular_ligament|Anterior sternoclavicular ligament|Ligamentum sternoclaviculare anterius|Reinforces the front of the joint between the breastbone and collarbone.|Anterior medial clavicle to the manubrium.
Posterior_Sternoclavicular_ligament|Posterior sternoclavicular ligament|Ligamentum sternoclaviculare posterius|Reinforces the back of the sternoclavicular joint and checks excessive displacement.|Posterior medial clavicle to the manubrium.
Sternoclavicular_capsule|Sternoclavicular joint capsule|Capsula articularis articulationis sternoclavicularis|Encloses the joint that lets the clavicle move relative to the chest.|Articular margins of the medial clavicle, manubrium and first costal cartilage.
Articular_capsule_of_elbow_joint|Elbow joint capsule|Capsula articularis articulationis cubiti|Encloses the elbow articulations while permitting bending, straightening and forearm rotation.|Distal humerus to the proximal ulna and annular ligament.
Articular_capsule_of_glenohumeral_joint|Shoulder joint capsule|Capsula articularis articulationis glenohumeralis|Encloses the shoulder joint and accommodates its wide range of movement.|Glenoid margin and labrum to the anatomical neck of the humerus, extending lower inferiorly.
Conoid_ligament|Conoid ligament|Ligamentum conoideum|The medial part of the coracoclavicular ligament helps suspend the scapula.|Base of the coracoid to the conoid tubercle of the clavicle.|coracoclavicular
Trapezoid_ligament|Trapezoid ligament|Ligamentum trapezoideum|The lateral part of the coracoclavicular ligament helps resist displacement of the clavicle relative to the scapula.|Coracoid process to the trapezoid line of the clavicle.|coracoclavicular
Coraco-acromial_ligament|Coracoacromial ligament|Ligamentum coracoacromiale|Forms an arch above the humeral head with the coracoid and acromion.|Coracoid process to the acromion.
Coracohumeral_ligament|Coracohumeral ligament|Ligamentum coracohumerale|Strengthens the upper shoulder capsule and helps support the hanging arm.|Base of the coracoid to the greater and lesser tubercles through the capsule.
Costoclavicular_ligament|Costoclavicular ligament|Ligamentum costoclaviculare|Anchors the medial clavicle and limits how far it can rise.|First rib and its cartilage to the undersurface of the clavicle.
Interclavicular_ligament|Interclavicular ligament|Ligamentum interclaviculare|Links the clavicles and helps resist downward movement of the shoulder girdle.|Medial clavicles across the upper margin of the manubrium.
Glenoid_labrum|Glenoid labrum|Labrum glenoidale|A fibrocartilage rim that deepens the shoulder socket and provides attachment for the capsule and long head of biceps.|Rim of the glenoid cavity of the scapula.
Inferior_glenohumeral_ligament|Inferior glenohumeral ligament|Ligamentum glenohumerale inferius|Forms a capsular sling that supports the humeral head when the arm is raised.|Inferior glenoid rim and labrum to the lower humeral neck.
Middle_glenohumeral_ligament|Middle glenohumeral ligament|Ligamentum glenohumerale medium|Reinforces the front of the shoulder capsule and checks forward translation of the humeral head.|Anterior glenoid region to the anterior anatomical neck of the humerus.
Superior_glenohumeral_ligament|Superior glenohumeral ligament|Ligamentum glenohumerale superius|Helps support the humeral head when the arm rests at the side.|Superior glenoid and labral region to the humerus near the lesser tubercle.
Inferior_transverse_scapular_ligament|Inferior transverse scapular ligament|Ligamentum transversum scapulae inferius|Bridges the spinoglenoid notch on the back of the scapula.|Scapular spine to the posterior glenoid neck.
Superior_transverse_scapular_ligament|Superior transverse scapular ligament|Ligamentum transversum scapulae superius|Bridges the suprascapular notch, forming a passage for the suprascapular nerve.|Margins of the suprascapular notch.
Transverse_humeral_ligament|Transverse humeral ligament|Ligamentum transversum humeri|Bridges the groove carrying the long biceps tendon.|Greater to lesser tubercle of the humerus.
Quadrate_ligament|Quadrate ligament|Ligamentum quadratum|Steadies the proximal radioulnar joint during forearm rotation.|Inferior margin of the radial notch of the ulna to the radial neck.
Radial_annular_ligament|Annular ligament of radius|Ligamentum anulare radii|Holds the radial head against the ulna while allowing it to rotate.|Anterior and posterior margins of the radial notch of the ulna.
Radial_collateral_ligament_of_elbow|Radial collateral ligament of elbow|Ligamentum collaterale radiale|Supports the outer elbow against sideways loading.|Lateral epicondyle of the humerus to the annular ligament.
Ulnar_collateral_ligament_of_elbow|Ulnar collateral ligament of elbow|Ligamentum collaterale ulnare|Resists forces that open the inner side of the elbow.|Medial epicondyle to the coronoid process and olecranon of the ulna.
Oblique_cord_or_radio-ulnar_syndesmosis|Oblique cord|Chorda obliqua|Helps bind the proximal radius and ulna together.|Proximal ulna to the radius just below the radial tuberosity.
Articular_disc_of_steroclavicular_joint|Sternoclavicular disc|Discus articularis sternoclavicularis|Divides the joint into two cavities and helps distribute forces from the arm.|Medial clavicle, first costal cartilage and joint capsule.
Bicipitoradial_bursa|Bicipitoradial bursa|Bursa bicipitoradialis|Reduces rubbing between the distal biceps tendon and the radial tuberosity during forearm rotation.
Coracobrachial_bursa|Coracobrachial bursa|Bursa coracobrachialis|Provides a gliding plane around the coracobrachialis near its origin.
Infraserratus_bursa|Infraserratus bursa|Bursa infraserrata|Allows serratus anterior to slide against the chest wall.
Supraserratus_bursa|Supraserratus bursa|Bursa supraserrata|Allows the scapula and subscapularis to glide over serratus anterior.
Interosseous_cubital_bursa|Interosseous cubital bursa|Bursa cubitalis interossea|Reduces friction between the distal biceps tendon and neighbouring proximal forearm structures.
Intratendinous_olecranon_bursa|Intratendinous olecranon bursa|Bursa intratendinea olecrani|Facilitates sliding within the triceps tendon near the tip of the elbow.
Subcutaneous_olecranon_bursa|Subcutaneous olecranon bursa|Bursa subcutanea olecrani|Cushions the tip of the elbow and allows the overlying skin to glide.
Subcutaneous_acromial_bursa|Subcutaneous acromial bursa|Bursa subcutanea acromialis|Cushions the skin over the acromion.
Subacromial_bursa|Subacromial part|Bursa subacromialis|Allows the rotator cuff to glide beneath the acromial arch.||subacromial
Subdeltoid_bursa|Subdeltoid part|Bursa subdeltoidea|Reduces friction between the deltoid and the underlying cuff and proximal humerus.||subacromial
Long_head_of_biceps_brachii_tendon_sheath|Long biceps tendon sheath|Vagina synovialis intertubercularis|Helps the long biceps tendon glide through the intertubercular groove.
Subtendinous_bursa_of_infraspinatus_muscle|Infraspinatus bursa|Bursa subtendinea musculi infraspinati|Reduces friction beneath the infraspinatus tendon as the shoulder rotates.
Subtendinous_bursa_of_latissimus_dorsi|Latissimus dorsi bursa|Bursa subtendinea musculi latissimi dorsi|Reduces friction beneath the latissimus tendon near its humeral insertion.
Subtendinous_bursa_of_subscapularis|Subscapularis bursa|Bursa subtendinea musculi subscapularis|Allows the subscapularis tendon to glide against the anterior scapular neck.
Subtendinous_bursa_of_teres_major|Teres major bursa|Bursa subtendinea musculi teretis majoris|Reduces friction beneath the teres major tendon near its insertion.
Subtendinous_bursa_of_trapezius|Trapezius bursa|Bursa subtendinea musculi trapezii|Allows the lower trapezius tendon to glide over the scapular spine.
Subtendinous_bursa_of_triceps_brachii|Subtendinous triceps bursa|Bursa subtendinea musculi tricipitis brachii|Allows the triceps tendon to glide over the olecranon.
""")
)
named.update(
    table("""
Art_cart_of_humerus_distal_end|Distal humeral cartilage|Cartilago articularis extremitatis distalis humeri|Provides a low-friction bearing where the humerus meets the radius and ulna.
Art_cart_of_humerus_head|Humeral head cartilage|Cartilago articularis capitis humeri|Covers the ball of the shoulder and distributes load against the glenoid.
Art_cart_of_radius_head|Radial head cartilage|Cartilago articularis capitis radii|Lets the radial head glide against the humerus and rotate against the ulna.
Art_cart_of_ulna__proximal_end_|Proximal ulnar cartilage|Cartilago articularis extremitatis proximalis ulnae|Provides a smooth surface for elbow flexion and extension and proximal radioulnar rotation.
Articular_cartilage_of_acromioclavicular_joint_on_clavicle|Acromioclavicular cartilage · clavicle|Cartilago articularis extremitatis acromialis claviculae|Forms the clavicular bearing surface of the acromioclavicular joint.
Articular_cartilage_of_acromioclavicular_joint_on_scapula|Acromioclavicular cartilage · acromion|Cartilago articularis acromii|Forms the scapular bearing surface of the acromioclavicular joint.
Articular_cartilage_of_glenohumeral_joint_on_scapula|Glenoid cartilage|Cartilago articularis cavitatis glenoidalis|Provides the smooth socket surface on which the humeral head moves.
Articular_cartilage_of_sternoclavicular_joint_on_clavicle|Sternoclavicular cartilage · clavicle|Cartilago articularis extremitatis sternalis claviculae|Provides the clavicular bearing surface at the sternoclavicular joint.
art_cart_of_sternoclavicular_joint_on_manubrium|Sternoclavicular cartilage · sternum|Cartilago articularis incisurae clavicularis sterni|Forms the sternal bearing surface of the sternoclavicular joint.
art_cart_of_sternocostal_joint_on_manubrium|Sternocostal cartilage · manubrium|Cartilago articularis manubrii sterni|Supports articulation between the upper costal cartilages and the manubrium.
art_cart_of_sternocostal_joints_on_sternal_body|Sternocostal cartilage · sternal body|Cartilago articularis corporis sterni|Supports movement where costal cartilages meet the body of the sternum.
art_cart_of_Atlas__C1|Atlas articular cartilage|Cartilago articularis atlantis|Provides smooth joint surfaces for head and upper neck movement.
art_cart_of_Axis__C2|Axis articular cartilage|Cartilago articularis axis|Provides smooth joint surfaces for upper neck rotation and movement.
""")
)
carpals = {
    "Scaphoid": "scaphoideum",
    "Lunate_bone": "lunatum",
    "Triquetrum": "triquetrum",
    "Pisiform": "pisiforme",
    "Trapezium": "trapezium",
    "Trapezoid": "trapezoideum",
    "Capitate": "capitatum",
    "Hamate": "hamatum",
}
for key, latin in carpals.items():
    action = "A wrist bone that helps the carpal rows transfer load and move together."
    if key == "Pisiform":
        action = "A small bone in the flexor carpi ulnaris tendon that increases its leverage."
    named[key] = note(key.split("_")[0], "Os " + latin, action)
named["Sesamoid_bones_of_hand"] = note(
    "Hand sesamoid bones",
    "Ossa sesamoidea manus",
    "Small bones in tendons that protect them and improve leverage.",
)
digits = ["thumb", "index finger", "middle finger", "ring finger", "little finger"]
roman = "I II III IV V VI VII VIII IX X XI XII".split()


def anatomy(raw):
    key = re.sub(r"\.r\.?(-[0-9a-f]+)?$|\.-[0-9a-f]+$", "", raw)
    for lig in ("Conoid_ligament", "Trapezoid_ligament"):
        if key.startswith(lig):
            key = lig
    if key in named:
        return named[key]
    if match := re.match(r"(\d+)\w*_metacarpal", key):
        n = int(match[1])
        return note(
            f"Metacarpal {n} · {digits[n - 1]}",
            "Os metacarpi " + roman[n - 1],
            "Forms a strut of the palm and supports the knuckle of the "
            + digits[n - 1]
            + ".",
        )
    if match := re.match(r"(Proximal|Middle|Distal)_phalanx_of_(\d)", key):
        part, n = match[1], int(match[2])
        term = {"Proximal": "proximalis", "Middle": "media", "Distal": "distalis"}[part]
        return note(
            f"{digits[n - 1].capitalize()} · {part.lower()} phalanx",
            f"Phalanx {term} digiti {roman[n - 1]} manus",
            "A segment of the "
            + digits[n - 1]
            + " that acts as a lever during grasp and release.",
        )
    if match := re.match(r"Rib__(\d+)", key):
        n = int(match[1])
        return note(
            f"Rib {n}",
            "Costa " + roman[n - 1],
            "Forms part of the chest wall and moves with breathing.",
        )
    if match := re.search(r"(?:vertebra|Atlas|Axis)__(C|T)(\d+)", key):
        level, n = match[1], int(match[2])
        name = {"C": "Cervical", "T": "Thoracic"}[level] + f" vertebra {level}{n}"
        latin = (
            "Vertebra "
            + {"C": "cervicalis", "T": "thoracica"}[level]
            + " "
            + roman[n - 1]
        )
        if level == "C" and n <= 2:
            return (
                note(
                    "Atlas · C1",
                    "Atlas",
                    "Supports the skull and allows the head to nod.",
                )
                if n == 1
                else note(
                    "Axis · C2",
                    "Axis",
                    "Its dens provides a pivot for turning the head.",
                )
            )
        return note(
            name,
            latin,
            "Supports the neck and protects the spinal cord."
            if level == "C"
            else "Supports the trunk, protects the spinal cord and articulates with the ribs.",
        )
    if match := re.match(r"(\d+)\w*_rib_art_cart_of_(head|tubercle)", key):
        n, part = int(match[1]), match[2]
        latin = "capitis" if part == "head" else "tuberculi"
        return note(
            f"Rib {n} · {part} cartilage",
            f"Cartilago articularis {latin} costae {roman[n - 1]}",
            f"Provides a smooth bearing where the rib {part} meets the thoracic spine.",
        )
    if match := re.match(r"Costal_cart_of_(\d+)", key):
        n = int(match[1])
        return note(
            f"Costal cartilage {n}",
            "Cartilago costalis " + roman[n - 1],
            "Adds flexibility to the front end of the rib so the chest wall can move during breathing.",
        )
    if match := re.match(r"Annulus_fibrosus_([CT]\d+)_([CTL]\d+)", key, re.I):
        span = match[1] + "–" + match[2]
        return note(
            "Disc " + span + " · outer ring",
            "Anulus fibrosus (" + span + ")",
            "The fibrous outer ring of the disc resists twisting and contains its soft core.",
            "Between the adjacent vertebral bodies and their endplates.",
        )
    if key in ("Nucleus_pulposus_C2-T1", "Nucleus_pulposus_T1-L1"):
        span = key.split("_")[-1].replace("-", "–")
        return note(
            "Disc cores · " + span,
            "Nuclei pulposi (" + span + ")",
            "The water-rich centres of these discs distribute compressive load. The atlas groups these cores together.",
        )
    if match := re.match(r"Vertebra_([CT]\d+)_art_cart", key):
        return note(
            "Vertebral cartilage · " + match[1],
            "Cartilago articularis vertebrae " + match[1],
            "Covers the vertebral joint surfaces and allows adjacent vertebrae to glide.",
        )
    return None


layer_names = {
    "muscles": "Muscles",
    "bones": "Bones",
    "cartilages": "Cartilage & discs",
    "joints-ligaments": "Capsules & ligaments",
    "tendons-fascia": "Tendons",
    "bursae": "Bursae & sheath",
}
layers, entries = [], []
for group in manifest["groups"]:
    layer = group["id"]
    if layer not in layer_names:
        continue
    data = (source / group["file"]).read_bytes()
    assert hashlib.sha256(data).hexdigest() == group["sha256"]
    length = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20 : 20 + length])
    binary = data[20 + length :]
    nodes, meshes = [], []
    for node in gltf["nodes"]:
        raw = node["name"]
        entry = anatomy(raw)
        if not entry:
            continue
        if raw == "Scapula.r.":
            families[raw] = entry
            payload = bytearray(binary[8:])
            parts = scapula.partition(gltf, node, source / group["file"], payload)
            for (part, mesh), region in zip(parts, scapula.REGIONS, strict=True):
                _, name, latin, action, attachments, aliases = region
                info = entry if part["name"] == raw else dict(
                    aliases=aliases, **note(name, latin, action, attachments, raw)
                )
                entries.append(dict(id=part["name"], layer=layer, **info))
                nodes.append({**part, "mesh": len(meshes)})
                meshes.append(mesh)
            gltf["buffers"][0]["byteLength"] = len(payload)
            binary = struct.pack("<I4s", len(payload), b"BIN\0") + payload
            continue
        display_layer = (
            "cartilages"
            if raw.startswith(("Acromioclavicular_disc", "Glenoid_labrum"))
            else layer
        )
        entries.append(dict(id=raw, layer=display_layer, **entry))
        mesh = gltf["meshes"][node["mesh"]]
        nodes.append({**node, "mesh": len(meshes)})
        meshes.append(mesh)
    gltf["nodes"], gltf["meshes"] = nodes, meshes
    gltf["scenes"] = [{"nodes": list(range(len(nodes)))}]
    content = json.dumps(gltf, separators=(",", ":")).encode()
    content += b" " * (-len(content) % 4)
    (out / (layer + ".glb")).write_bytes(
        struct.pack(
            "<4sIIII",
            b"glTF",
            2,
            20 + len(content) + len(binary),
            len(content),
            0x4E4F534A,
        )
        + content
        + binary
    )
    layers.append(
        dict(
            id=layer, name=layer_names[layer], color=group["color"], file=layer + ".glb"
        )
    )
assert set(named) - {"Conoid_ligament", "Trapezoid_ligament", "Scapula"} <= {
    re.sub(r"\.r\.?(-[0-9a-f]+)?$", "", e["id"]) for e in entries
}
assert set(families) == {e["parent"] for e in entries if e["parent"]}
# The hand-modelled implant is a separate asset in the source bone's coordinates.
layers.append(dict(id="metal-work", name="Metal work + incision", color="#90A2AF",
                   file="metal-work.glb", metalness=0.5, roughness=0.35))
entries.append(dict(
    id="Humeral_fixation_plate", layer="metal-work",
    **note("Humeral plate and screws", "",
           "The 90 mm three-hole PHILOS plate holds the upper humerus in position with T15 StarDrive (Torx) screws.",
           "The plate sits beneath the left deltoid. Six upper screws and three shaft screws "
           "approximate the positions visible in the X-rays."),
    aliases="metal work metalwork fixation hardware implant PHILOS 90 mm three-hole",
))
entries.append(dict(
    id="Deltopectoral_incision", layer="metal-work",
    **note("Deltopectoral incision", "",
           "An approximate trace of the skin incision. It starts near the groove "
           "between the deltoid and pectoralis major, then curves down over the anterior deltoid."),
    aliases="scar surgical approach skin incision", file="incision.glb",
    color="#63334c", metalness=0, roughness=0.85,
))
(out / "catalog.json").write_text(
    json.dumps(
        dict(
            about=dict(
                description="I had an accident that broke the top of my humerus and "
                            "I want to understand what is going on in my shoulder.",
                metalWork='The "Metal work and incision" layer is the result of the '
                          'operation I had to fix it.',
            ),
            layers=layers, entries=entries, families=families,
        ),
        ensure_ascii=False,
        indent=2,
    )
    + "\n"
)
print(
    f"Prepared {len(entries)} individually selectable meshes in {len(layers)} layers."
)
