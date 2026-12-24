"""Curated educational content for the four CNN output classes.

These are general references for education, not findings about an uploaded scan.
"""

import copy


FIELD_LABELS = {
    "detailed_medical_information": {
        "what_it_is": "What the condition is",
        "structures_involved": "Structures generally involved",
        "how_it_develops": "How it may develop",
        "types_or_classifications": "Common types or classifications",
        "how_doctors_confirm": "How clinicians investigate and confirm it",
    },
    "possible_causes_and_risk_factors": {
        "known_causes": "Known causes",
        "common_risk_factors": "Recognized risk factors",
        "genetic_or_environmental_factors": "Genetic or environmental factors",
        "research_uncertainties": "What remains uncertain",
        "cause_note": "Important context",
    },
    "common_symptoms": {
        "early_symptoms": "Early or subtle symptoms",
        "common_symptoms": "Symptoms that may occur",
        "advanced_or_complicated_symptoms": "Symptoms in complicated cases",
        "size_and_location": "Why symptoms vary",
        "scan_caveat": "Relationship to this scan",
    },
    "possible_complications": {
        "complications": "Possible complications",
        "scan_caveat": "Relationship to this scan",
    },
    "treatment_and_management": {
        "monitoring_and_follow_up": "Monitoring and follow-up",
        "specialist_directed_treatment": "Specialist-directed treatment",
        "surgical_options": "Surgical options",
        "radiation_or_other_approaches": "Radiation and other approaches",
        "rehabilitation_and_support": "Rehabilitation and supportive care",
        "treatment_decisions": "What influences treatment decisions",
    },
    "prevention_and_care": {
        "risk_reduction": "Evidence-based risk reduction",
        "general_health_guidance": "General care guidance",
        "follow_up": "Follow-up",
        "urgent_attention": "When to seek urgent care",
    },
    "specialists": {
        "radiologist": "Radiologist",
        "neurologist": "Neurologist",
        "neurosurgeon": "Neurosurgeon",
        "neuro_oncologist_or_oncologist": "Neuro-oncologist or oncologist",
        "other_specialists": "Other relevant specialists",
    },
}

SECTION_TITLES = {
    "detailed_medical_information": "B. Detailed medical information",
    "possible_causes_and_risk_factors": "C. Possible causes and risk factors",
    "common_symptoms": "D. Common symptoms",
    "possible_complications": "E. Possible complications",
    "treatment_and_management": "F. Treatment and management",
    "prevention_and_care": "G. Prevention and care",
    "specialists": "H. Specialists and their roles",
}

SOURCES = {
    "nci_adult_cns": {
        "title": "Adult Central Nervous System Tumors Treatment (PDQ), patient version",
        "organization": "National Cancer Institute",
        "url": "https://www.cancer.gov/types/brain/patient/adult-brain-treatment-pdq",
    },
    "nhs_brain_tumours": {
        "title": "Brain tumours",
        "organization": "NHS",
        "url": "https://www.nhs.uk/conditions/brain-tumours/",
    },
    "cruk_meningioma": {
        "title": "Meningioma",
        "organization": "Cancer Research UK",
        "url": "https://www.cancerresearchuk.org/about-cancer/brain-tumours/types/meningioma",
    },
    "cruk_pituitary": {
        "title": "Pituitary tumours (pituitary adenomas)",
        "organization": "Cancer Research UK",
        "url": "https://www.cancerresearchuk.org/about-cancer/brain-tumours/types/pituitary-tumours",
    },
}

LIMITATIONS = [
    "This is an experimental educational prototype, not a diagnostic medical device.",
    "The CNN predicts one of four image classes; that prediction is not a confirmed diagnosis.",
    "The model assessed only image-level pixel patterns for those four categories.",
    "Not assessed by this model: tumor presence as a confirmed finding, exact anatomy or location, dimensions, grade, stage, tissue damage, segmentation, hormone function, or other abnormalities.",
    "The model score is not calibrated clinical certainty and can be wrong or fail to generalize.",
    "A qualified radiologist must review the original scan with the full imaging series and clinical context.",
]

_GENERAL_SYMPTOM_CAVEAT = (
    "These are general symptoms reported in people with a confirmed condition; "
    "the CNN cannot observe symptoms and this scan classification does not show "
    "that any of them are present."
)
_URGENT_CARE = (
    "Seek emergency medical care for a first seizure, sudden severe or rapidly "
    "worsening headache, fainting or reduced alertness, sudden weakness or "
    "numbness, new loss of vision or speech, or rapidly worsening balance. "
    "Do not wait for an AI report if urgent symptoms occur."
)

MEDICAL_KNOWLEDGE = {
    "glioma": {
        "category_explanation": (
            "The classifier selected its glioma image category. This is not "
            "confirmation that a glioma is present."
        ),
        "report_prompt": (
            "Write specifically about gliomas arising from glial-lineage cells. "
            "Do not substitute meningioma or pituitary-tumor facts. Distinguish "
            "astrocytic, oligodendroglial and other glioma groups in general terms; "
            "never assign a subtype, molecular marker, grade or location to this "
            "image."
        ),
        "sections": {
            "detailed_medical_information": {
                "what_it_is": (
                    "A glioma is a group of primary central nervous system tumors "
                    "that arise from glial-lineage cells, which support and protect "
                    "nerve cells. The word covers different diseases with different "
                    "biological behavior; it is not one single tumor type."
                ),
                "structures_involved": (
                    "Gliomas can arise in brain tissue and, less commonly, in the "
                    "spinal cord. The specific structures involved vary. This "
                    "classifier processes an image as a whole and does not identify "
                    "a brain lobe, a structure, or a tumor boundary."
                ),
                "how_it_develops": (
                    "A glioma develops when cells acquire changes that disrupt "
                    "normal growth controls. The relevant cell lineage and "
                    "molecular features differ between tumors. This general "
                    "description cannot explain why a particular person has "
                    "symptoms or establish that a tumor is present here."
                ),
                "types_or_classifications": (
                    "Clinicians distinguish glioma families such as astrocytic and "
                    "oligodendroglial tumors, and classify them using tissue "
                    "appearance, molecular testing and current diagnostic "
                    "standards. Grade and molecular subtype require clinical "
                    "investigation, often including tissue; the CNN's four-class "
                    "output does not provide either."
                ),
                "how_doctors_confirm": (
                    "A specialist evaluates symptoms and examination findings, "
                    "reviews the complete MRI study and may request additional "
                    "imaging. When appropriate, biopsy or surgery provides tissue "
                    "for pathology and molecular tests. A radiologist and treating "
                    "team interpret those results together; a single image "
                    "classifier cannot confirm glioma."
                ),
            },
            "possible_causes_and_risk_factors": {
                "known_causes": (
                    "The cause of most adult brain and spinal cord tumors is not "
                    "known. Gliomas are associated with biological changes in "
                    "tumor cells, but those changes do not usually identify a "
                    "simple preventable cause."
                ),
                "common_risk_factors": (
                    "Most people diagnosed with a glioma do not have a clearly "
                    "identified cause. Prior exposure to ionizing radiation and "
                    "some uncommon inherited conditions are recognized risk "
                    "factors for certain central nervous system tumors; a risk "
                    "factor does not mean a tumor will develop."
                ),
                "genetic_or_environmental_factors": (
                    "Rare inherited syndromes, including neurofibromatosis and "
                    "Li-Fraumeni syndrome, can increase risk for some brain "
                    "tumors. Certain occupational or environmental exposures "
                    "have been studied, but an association cannot establish the "
                    "cause in an individual."
                ),
                "research_uncertainties": (
                    "Researchers continue to study environmental exposures, "
                    "tumor-cell genetics and other possible influences. For most "
                    "gliomas, no single trigger is established. Do not infer a "
                    "cause from this model category."
                ),
                "cause_note": (
                    "The exact cause, personal risk and family risk cannot be "
                    "determined from this MRI image classification."
                ),
            },
            "common_symptoms": {
                "early_symptoms": (
                    "Some people have no obvious early symptoms. Others may notice "
                    "a new or persistent headache, a first seizure, or a gradual "
                    "change in a neurological function."
                ),
                "common_symptoms": (
                    "Depending on the condition, reported symptoms can include "
                    "seizures, headaches, nausea, changes in thinking or behavior, "
                    "weakness, altered sensation, or vision, speech or balance "
                    "problems. These symptoms have many possible causes."
                ),
                "advanced_or_complicated_symptoms": (
                    "A confirmed tumor that grows or affects important pathways "
                    "may be associated with worsening seizures, progressive "
                    "weakness, language or cognitive difficulties, or raised "
                    "pressure symptoms. This is general information, not a "
                    "prediction of progression."
                ),
                "size_and_location": (
                    "Symptoms depend on the tumor's actual type, growth, size and "
                    "location, as well as a person's health. The CNN does not "
                    "measure or locate a tumor, so it cannot relate this result "
                    "to a symptom."
                ),
                "scan_caveat": _GENERAL_SYMPTOM_CAVEAT,
            },
            "possible_complications": {
                "complications": (
                    "For a confirmed glioma, possible complications can include "
                    "seizures, swelling or pressure effects, focal neurological "
                    "changes, and changes in cognition or communication. Risks "
                    "vary widely by tumor biology, location and treatment. "
                    "Treatment can also have side effects that a care team "
                    "discusses individually."
                ),
                "scan_caveat": (
                    "None of these complications is established by this "
                    "four-class image prediction. The scan has not been assessed "
                    "for swelling, damage, location or severity by this model."
                ),
            },
            "treatment_and_management": {
                "monitoring_and_follow_up": (
                    "Follow-up is planned by specialists using the confirmed "
                    "diagnosis, the full MRI study, symptoms and treatment "
                    "response. Observation may be appropriate in selected "
                    "situations; the model cannot recommend monitoring intervals."
                ),
                "specialist_directed_treatment": (
                    "Care may include maximal safe surgery or biopsy, radiation "
                    "therapy and tumor-specific systemic treatment, selected "
                    "according to pathology and molecular results. No treatment "
                    "is recommended by this prototype."
                ),
                "surgical_options": (
                    "A neurosurgical team may consider biopsy or removal of as "
                    "much tumor as can be safely reached. The plan depends on "
                    "functional anatomy and full clinical imaging, none of which "
                    "this classifier evaluates."
                ),
                "radiation_or_other_approaches": (
                    "Radiation therapy and other oncology treatments may be "
                    "considered for particular confirmed glioma types. The "
                    "choice, sequence and suitability are determined by the "
                    "multidisciplinary team; this report does not name a regimen."
                ),
                "rehabilitation_and_support": (
                    "Depending on needs, supportive care can include physical, "
                    "occupational, speech-language or cognitive rehabilitation, "
                    "symptom support and psychosocial services."
                ),
                "treatment_decisions": (
                    "Decisions depend on confirmed tumor type, molecular findings, "
                    "grade, actual size and location, symptoms, age, overall "
                    "health, patient preferences and further investigations."
                ),
            },
            "prevention_and_care": {
                "risk_reduction": (
                    "There is no established general lifestyle measure that "
                    "prevents most gliomas. People with a known inherited "
                    "syndrome can ask a clinician or genetic counselor about "
                    "individualized advice."
                ),
                "general_health_guidance": (
                    "Discuss persistent or new neurological symptoms with a "
                    "health professional. Do not avoid medically indicated "
                    "imaging or treatment because of general information in "
                    "this report."
                ),
                "follow_up": (
                    "If a tumor is diagnosed, follow the treating team's "
                    "individual imaging and appointment plan. This classifier "
                    "does not track change over time."
                ),
                "urgent_attention": _URGENT_CARE,
            },
            "specialists": {
                "radiologist": (
                    "Reviews the original MRI sequences and produces an imaging "
                    "interpretation; this is essential because the CNN is not a "
                    "radiologist."
                ),
                "neurologist": (
                    "Assesses neurological symptoms and examination findings, "
                    "and helps evaluate alternative causes."
                ),
                "neurosurgeon": (
                    "Evaluates whether biopsy or surgery is appropriate and "
                    "explains potential benefits and risks."
                ),
                "neuro_oncologist_or_oncologist": (
                    "Coordinates specialist cancer care and discusses oncology "
                    "treatments if a tumor is confirmed."
                ),
                "other_specialists": (
                    "A pathologist interprets tissue and molecular tests; "
                    "rehabilitation professionals can support function when "
                    "needed."
                ),
            },
        },
        "sources": ["nci_adult_cns", "nhs_brain_tumours"],
    },
    "meningioma": {
        "category_explanation": (
            "The classifier selected its meningioma image category. This is not "
            "confirmation that a meningioma is present."
        ),
        "report_prompt": (
            "Write specifically about meningiomas arising from the meninges. "
            "Do not substitute glioma or pituitary facts. Explain that many "
            "diagnosed meningiomas are slow-growing, but the CNN cannot determine "
            "whether one exists or its grade."
        ),
        "sections": {
            "detailed_medical_information": {
                "what_it_is": (
                    "A meningioma is a tumor that develops from cells in the "
                    "meninges, the protective layers around the brain and spinal "
                    "cord. Many diagnosed meningiomas are non-cancerous and "
                    "slow-growing, but behavior varies and requires clinical "
                    "assessment."
                ),
                "structures_involved": (
                    "Meningiomas can arise from the coverings around the brain "
                    "or spinal cord and may affect nearby structures by pressure "
                    "or growth. This model does not identify those coverings, "
                    "a nearby structure, or a tumor location."
                ),
                "how_it_develops": (
                    "Meningiomas develop when meninges-associated cells grow "
                    "abnormally. Many remain slow-growing, while some behave "
                    "more actively. A scan category cannot reveal the biology "
                    "or growth rate of an individual lesion."
                ),
                "types_or_classifications": (
                    "Clinicians classify meningiomas using tissue and molecular "
                    "features, including grades 1, 2 and 3. Grade 1 is the most "
                    "common and usually slower-growing; higher grades can behave "
                    "more aggressively. Grade and subtype require specialist "
                    "diagnostic work and are not outputs of this CNN."
                ),
                "how_doctors_confirm": (
                    "A radiologist reviews the complete MRI and its relationship "
                    "to surrounding structures. Clinical assessment and, when "
                    "needed, surgery or biopsy with pathology help confirm the "
                    "diagnosis and grade. The classifier's meningioma label is "
                    "not confirmation."
                ),
            },
            "possible_causes_and_risk_factors": {
                "known_causes": (
                    "The exact cause of most meningiomas is unclear. A confirmed "
                    "meningioma is not evidence that a person did anything to "
                    "cause it."
                ),
                "common_risk_factors": (
                    "Risk increases with age, and meningiomas are diagnosed more "
                    "often in women. These population-level associations do not "
                    "predict an individual's result."
                ),
                "genetic_or_environmental_factors": (
                    "Prior radiation treatment to the head and rare inherited "
                    "conditions such as neurofibromatosis type 2 or familial "
                    "schwannomatosis may be relevant for some people. Hormonal "
                    "influences are studied, but this model cannot assess them."
                ),
                "research_uncertainties": (
                    "The biological reasons for the age and sex patterns and "
                    "the role of hormonal or environmental influences continue "
                    "to be studied. Most cases do not have a single known cause."
                ),
                "cause_note": (
                    "The actual cause and personal risk cannot be determined "
                    "from this MRI classification."
                ),
            },
            "common_symptoms": {
                "early_symptoms": (
                    "Many meningiomas cause no symptoms and may be discovered "
                    "during imaging performed for another reason. When symptoms "
                    "occur, they may develop gradually."
                ),
                "common_symptoms": (
                    "Depending on where a confirmed tumor presses, symptoms may "
                    "include headaches, seizures, weakness, changes in vision "
                    "or hearing, altered smell, or other focal neurological "
                    "changes."
                ),
                "advanced_or_complicated_symptoms": (
                    "A growing or strategically located meningioma can cause "
                    "progressive neurological problems or pressure-related "
                    "symptoms. These possibilities do not mean the uploaded "
                    "image shows a growth or that a complication is present."
                ),
                "size_and_location": (
                    "Symptoms vary with actual size, growth and location, "
                    "including which nerves or brain regions are nearby. The "
                    "CNN cannot measure a lesion or locate it anatomically."
                ),
                "scan_caveat": _GENERAL_SYMPTOM_CAVEAT,
            },
            "possible_complications": {
                "complications": (
                    "For a confirmed meningioma, possible complications include "
                    "seizures, pressure on nearby brain or nerves, swelling, "
                    "vision or hearing effects, and weakness. Risks depend on "
                    "growth, location and treatment. Surgery or radiation can "
                    "also have individualized risks."
                ),
                "scan_caveat": (
                    "No complication, pressure effect, swelling or damage is "
                    "confirmed by this classifier. It does not assess tumor "
                    "size, anatomical location or adjacent tissue."
                ),
            },
            "treatment_and_management": {
                "monitoring_and_follow_up": (
                    "For some small, slow-growing or symptom-free diagnosed "
                    "meningiomas, clinicians may choose active monitoring with "
                    "planned follow-up imaging. Monitoring frequency is "
                    "individualized and cannot be set by this model."
                ),
                "specialist_directed_treatment": (
                    "Treatment may involve observation, surgery or focused "
                    "radiation depending on confirmed behavior and circumstances. "
                    "A specialist team discusses benefits, risks and alternatives."
                ),
                "surgical_options": (
                    "A neurosurgeon may consider removing as much of a confirmed "
                    "tumor as is safely possible. The approach depends on "
                    "anatomy and proximity to important nerves and blood "
                    "vessels, which are not assessed by the CNN."
                ),
                "radiation_or_other_approaches": (
                    "Radiotherapy, including stereotactic approaches, may be "
                    "considered for selected tumors that cannot be fully removed, "
                    "recur, or have higher-risk features. Suitability is a "
                    "specialist decision."
                ),
                "rehabilitation_and_support": (
                    "Rehabilitation or supportive services may help with "
                    "movement, communication, vision-related function, fatigue "
                    "or emotional needs after illness or treatment."
                ),
                "treatment_decisions": (
                    "Doctors consider confirmed grade and growth, actual size "
                    "and location, symptoms, effect on nearby structures, age, "
                    "overall health, prior treatment and patient preferences."
                ),
            },
            "prevention_and_care": {
                "risk_reduction": (
                    "There is no proven routine action that prevents most "
                    "meningiomas. Avoid unnecessary exposure to ionizing "
                    "radiation, while continuing medically indicated imaging "
                    "after discussing benefits and risks with a clinician."
                ),
                "general_health_guidance": (
                    "Seek medical advice for new, persistent or worsening "
                    "neurological symptoms. Do not treat this class label as "
                    "a diagnosis or as a reason to start or stop care."
                ),
                "follow_up": (
                    "People with a diagnosed meningioma should follow the "
                    "specialist's plan for appointments and imaging; after "
                    "treatment, follow-up is tailored to the individual."
                ),
                "urgent_attention": _URGENT_CARE,
            },
            "specialists": {
                "radiologist": (
                    "Interprets the complete MRI study and assesses the "
                    "appearance and relationship to surrounding anatomy."
                ),
                "neurologist": (
                    "Evaluates symptoms, neurological function and other "
                    "possible explanations."
                ),
                "neurosurgeon": (
                    "Assesses surgical options and risks if a tumor is "
                    "confirmed and treatment is being considered."
                ),
                "neuro_oncologist_or_oncologist": (
                    "May coordinate care for higher-grade, recurrent or "
                    "otherwise complex tumors, often with a multidisciplinary "
                    "team."
                ),
                "other_specialists": (
                    "Radiation oncologists, pathologists, ophthalmologists "
                    "and rehabilitation clinicians may be involved depending "
                    "on the confirmed case."
                ),
            },
        },
        "sources": ["cruk_meningioma", "nci_adult_cns", "nhs_brain_tumours"],
    },
    "pituitary": {
        "category_explanation": (
            "The classifier selected its pituitary image category. It does not "
            "confirm a pituitary-region tumor or hormone abnormality."
        ),
        "report_prompt": (
            "Write specifically about pituitary-region tumors and pituitary "
            "neuroendocrine tumors (PitNETs/adenomas). Do not use glioma or "
            "meningioma details. A classifier category does not prove a "
            "pituitary lesion or hormone abnormality."
        ),
        "sections": {
            "detailed_medical_information": {
                "what_it_is": (
                    "The pituitary is a small hormone-producing gland at the "
                    "base of the brain. Pituitary tumors, often called pituitary "
                    "adenomas or pituitary neuroendocrine tumors (PitNETs), "
                    "usually begin in gland cells; many are non-cancerous. The "
                    "CNN's pituitary class is not confirmation of such a tumor."
                ),
                "structures_involved": (
                    "A confirmed pituitary tumor may involve the gland and, "
                    "depending on its actual extent, nearby structures such "
                    "as the optic pathways. This classifier does not locate "
                    "the pituitary, examine those structures, or assess "
                    "hormone function."
                ),
                "how_it_develops": (
                    "Pituitary tumor cells may grow and can either produce "
                    "excess hormones or not produce a measurable excess. "
                    "Pressure on normal gland tissue can also affect hormone "
                    "levels. The model cannot identify these biological "
                    "behaviors."
                ),
                "types_or_classifications": (
                    "Clinicians group pituitary tumors by the hormone they "
                    "produce, if any, and by pathology and imaging features. "
                    "Some produce prolactin, growth hormone or ACTH; others "
                    "are non-functioning. Size categories are established "
                    "from dedicated diagnostic imaging, not this CNN."
                ),
                "how_doctors_confirm": (
                    "Investigation may include a dedicated pituitary MRI, "
                    "blood tests for pituitary and target-gland hormones, "
                    "visual-field testing, and specialist examination. "
                    "Pathology may be available if surgery is performed. "
                    "The four-class image label cannot confirm a lesion or "
                    "hormone diagnosis."
                ),
            },
            "possible_causes_and_risk_factors": {
                "known_causes": (
                    "The cause of most pituitary tumors is not known. Many "
                    "arise without an identifiable family history or a "
                    "modifiable exposure."
                ),
                "common_risk_factors": (
                    "There are no common lifestyle risk factors established "
                    "for most pituitary adenomas. A model label cannot estimate "
                    "personal risk."
                ),
                "genetic_or_environmental_factors": (
                    "Rare inherited conditions, including multiple endocrine "
                    "neoplasia type 1, Carney complex or familial isolated "
                    "pituitary adenoma, can increase risk in some families. "
                    "Genetic assessment is considered by clinicians when "
                    "the personal or family history suggests it."
                ),
                "research_uncertainties": (
                    "Research continues on pituitary tumor biology and "
                    "inherited susceptibility. For most people, no exact "
                    "cause is identified; environmental triggers are not "
                    "established as the explanation for an individual tumor."
                ),
                "cause_note": (
                    "The cause, hormone activity and family risk cannot be "
                    "determined from this image-classification result."
                ),
            },
            "common_symptoms": {
                "early_symptoms": (
                    "Some pituitary tumors cause no symptoms initially. Others "
                    "may cause gradual hormone-related changes, menstrual or "
                    "sexual-function changes, fatigue, or headaches; these "
                    "symptoms are not specific to pituitary disease."
                ),
                "common_symptoms": (
                    "Symptoms depend partly on hormone activity. Possible "
                    "features include changes in menstrual periods or libido, "
                    "unexpected milk production, changes in body size or "
                    "appearance over time, and symptoms related to altered "
                    "thyroid or adrenal hormone levels. A clinician must "
                    "evaluate any such symptoms."
                ),
                "advanced_or_complicated_symptoms": (
                    "A larger confirmed tumor may press on nearby visual "
                    "pathways or normal gland tissue and can be associated "
                    "with visual-field changes or hormone deficiency. Rarely, "
                    "sudden bleeding into a pituitary tumor (pituitary "
                    "apoplexy) can cause an emergency."
                ),
                "size_and_location": (
                    "Symptoms depend on hormone type, actual tumor size and "
                    "relationship to nearby structures. This image classifier "
                    "does not measure size, determine exact location, test "
                    "hormones or identify visual-pathway pressure."
                ),
                "scan_caveat": _GENERAL_SYMPTOM_CAVEAT,
            },
            "possible_complications": {
                "complications": (
                    "For a confirmed pituitary tumor, complications may include "
                    "excess or deficient hormone production, effects on "
                    "fertility or metabolism, visual-field impairment if "
                    "nearby pathways are affected, and rare pituitary "
                    "apoplexy. Treatments can also affect normal pituitary "
                    "function and require specialist monitoring."
                ),
                "scan_caveat": (
                    "This report does not show that a tumor, hormone imbalance, "
                    "visual problem or complication exists. None is assessed "
                    "by the CNN."
                ),
            },
            "treatment_and_management": {
                "monitoring_and_follow_up": (
                    "Selected small or symptom-free diagnosed tumors may be "
                    "followed with planned MRI, hormone tests and clinical "
                    "review. Monitoring depends on hormone activity, growth "
                    "and proximity to important structures."
                ),
                "specialist_directed_treatment": (
                    "Treatment is specific to the tumor's hormone type and "
                    "clinical effects. Specialist-supervised hormone-targeted "
                    "medicines may be used for some functioning tumors; no "
                    "medicine or dose is prescribed here."
                ),
                "surgical_options": (
                    "When indicated, many pituitary tumors are approached "
                    "through the nose and sphenoid sinus (transsphenoidal "
                    "surgery). Other approaches may be considered in selected "
                    "cases. A neurosurgeon and pituitary team decide based "
                    "on full anatomy and clinical findings."
                ),
                "radiation_or_other_approaches": (
                    "Radiotherapy may be considered for selected residual, "
                    "recurrent or difficult-to-manage tumors. Hormone "
                    "replacement may be needed when gland function is "
                    "insufficient. These require individualized specialist "
                    "assessment."
                ),
                "rehabilitation_and_support": (
                    "Endocrine follow-up, visual assessment, fertility "
                    "counseling when relevant, and support for fatigue or "
                    "emotional wellbeing may form part of care."
                ),
                "treatment_decisions": (
                    "Decisions depend on confirmed tumor subtype and hormone "
                    "activity, actual size and growth, vision, gland function, "
                    "symptoms, age, health, prior care and patient preferences."
                ),
            },
            "prevention_and_care": {
                "risk_reduction": (
                    "There is no established general lifestyle measure that "
                    "prevents most pituitary tumors. People with a known "
                    "familial syndrome can ask about genetic counseling and "
                    "appropriate surveillance."
                ),
                "general_health_guidance": (
                    "Discuss persistent headaches, vision changes or possible "
                    "hormone-related symptoms with a clinician. Do not infer "
                    "a pituitary diagnosis from this model category."
                ),
                "follow_up": (
                    "If diagnosed, follow the endocrinology and neurosurgical "
                    "team's plan for imaging, hormone testing and appointments. "
                    "This CNN does not measure change over time."
                ),
                "urgent_attention": (
                    "Sudden severe headache with new visual loss or double "
                    "vision, vomiting, confusion, fainting or collapse can "
                    "be an emergency, including possible pituitary apoplexy. "
                    "Seek emergency care immediately. Also seek urgent care "
                    "for a first seizure or sudden weakness or speech loss."
                ),
            },
            "specialists": {
                "radiologist": (
                    "Reviews the original brain and pituitary MRI and "
                    "describes actual imaging findings for the clinical team."
                ),
                "neurologist": (
                    "Evaluates neurological symptoms and considers other "
                    "possible causes."
                ),
                "neurosurgeon": (
                    "Assesses whether an operation is appropriate and "
                    "discusses the approach and risks if a lesion is confirmed."
                ),
                "neuro_oncologist_or_oncologist": (
                    "May be involved for uncommon aggressive or complex "
                    "pituitary-region tumors and coordinates oncology care "
                    "when appropriate."
                ),
                "other_specialists": (
                    "An endocrinologist evaluates hormone function and "
                    "coordinates endocrine treatment; an ophthalmologist or "
                    "neuro-ophthalmologist can assess vision."
                ),
            },
        },
        "sources": ["cruk_pituitary", "nci_adult_cns"],
    },
    "notumor": {
        "category_explanation": (
            "The classifier selected its No Tumor class rather than one of its "
            "three trained tumor categories. It does not establish a healthy "
            "brain or rule out other abnormalities."
        ),
        "report_prompt": (
            "This is the No Tumor output class, not a disease diagnosis. Explain "
            "what the classifier did and did not classify. Do not imply the "
            "brain is healthy, normal, or free of abnormalities."
        ),
        "sections": {
            "detailed_medical_information": {
                "what_it_is": (
                    "No Tumor is a label in this model's training set, not a "
                    "medical condition or a comprehensive normal-scan result. "
                    "The classifier assigned this image to its No Tumor class "
                    "rather than to its three trained tumor-category classes."
                ),
                "structures_involved": (
                    "No specific anatomical structure is identified by this "
                    "class label. The model does not segment or systematically "
                    "review brain structures."
                ),
                "how_it_develops": (
                    "A classifier category does not describe a biological "
                    "process. It only reflects how this image's pixel patterns "
                    "matched the model's learned four-class categories."
                ),
                "types_or_classifications": (
                    "There are no disease subtypes for this output. The other "
                    "trained categories are glioma, meningioma and pituitary; "
                    "other tumors, diseases and imaging abnormalities are "
                    "outside this four-class label set."
                ),
                "how_doctors_confirm": (
                    "A qualified radiologist reviews the original scan and "
                    "all required sequences. If symptoms or clinical concern "
                    "remain, a healthcare professional may recommend further "
                    "tests. This classifier cannot confirm that a scan is "
                    "normal or rule out disease."
                ),
            },
            "possible_causes_and_risk_factors": {
                "known_causes": (
                    "A No Tumor prediction has no disease cause: it is a model "
                    "category, not a diagnosis."
                ),
                "common_risk_factors": (
                    "The model does not assess personal risk factors or "
                    "explain symptoms. Clinical risk depends on the person's "
                    "history and examination."
                ),
                "genetic_or_environmental_factors": (
                    "Genetic or environmental factors cannot be assessed "
                    "from this category. If there is a known family syndrome "
                    "or other concern, discuss it with a healthcare professional."
                ),
                "research_uncertainties": (
                    "This output only covers categories represented in the "
                    "training labels; it is not an exhaustive search for "
                    "brain conditions or abnormalities."
                ),
                "cause_note": (
                    "The prediction does not establish why a person has "
                    "symptoms and does not prove that no condition is present."
                ),
            },
            "common_symptoms": {
                "early_symptoms": (
                    "The No Tumor class does not predict whether a person has "
                    "early symptoms. Symptoms may be absent, present, or "
                    "unrelated to the categories the CNN was trained to recognize."
                ),
                "common_symptoms": (
                    "This model output cannot explain headaches, seizures, "
                    "vision changes, weakness, speech changes or other "
                    "symptoms. Many neurological symptoms have causes that "
                    "are not brain tumors."
                ),
                "advanced_or_complicated_symptoms": (
                    "No conclusion about severity or progression can be drawn "
                    "from this classification. If a person has worsening or "
                    "acute symptoms, clinical assessment is important even "
                    "when a model selects No Tumor."
                ),
                "size_and_location": (
                    "Tumor size and anatomical location are not measured by "
                    "this model. It does not localize findings or evaluate "
                    "whether a symptom has an imaging explanation."
                ),
                "scan_caveat": (
                    "The prediction does not show that symptoms are present "
                    "or absent and does not prove the brain is completely healthy."
                ),
            },
            "possible_complications": {
                "complications": (
                    "There is no disease-specific complication implied by a "
                    "No Tumor model label. A limitation of four-class "
                    "classification is that another tumor type, a non-tumor "
                    "abnormality, or a subtle finding may not be recognized."
                ),
                "scan_caveat": (
                    "The model did not assess all abnormalities and cannot "
                    "rule out disease. Only a qualified review of the original "
                    "scan and clinical context can address a medical concern."
                ),
            },
            "treatment_and_management": {
                "monitoring_and_follow_up": (
                    "A model category alone does not determine a need for "
                    "monitoring. Follow-up depends on symptoms, medical "
                    "history and the radiologist's interpretation."
                ),
                "specialist_directed_treatment": (
                    "No treatment is indicated by this class label. Do not "
                    "start, stop or delay care based on this prototype."
                ),
                "surgical_options": (
                    "This output does not identify a surgical condition. "
                    "A clinician would decide whether any procedure is "
                    "relevant after reviewing actual findings."
                ),
                "radiation_or_other_approaches": (
                    "No radiation or other tumor treatment can be inferred "
                    "from this output. Care should be based on a confirmed "
                    "clinical assessment."
                ),
                "rehabilitation_and_support": (
                    "If symptoms affect daily activities, a clinician can "
                    "advise whether rehabilitation or supportive care is "
                    "appropriate, regardless of this model result."
                ),
                "treatment_decisions": (
                    "Any care decision depends on symptoms, examination, "
                    "complete imaging and other tests, not this four-class "
                    "prediction alone."
                ),
            },
            "prevention_and_care": {
                "risk_reduction": (
                    "There is no specific prevention advice associated with "
                    "a No Tumor model category. Follow evidence-based advice "
                    "from your healthcare professionals."
                ),
                "general_health_guidance": (
                    "Keep any planned clinical appointments and share the "
                    "original scan with a qualified radiologist or clinician "
                    "if there are symptoms or concerns."
                ),
                "follow_up": (
                    "A radiologist's report and the healthcare professional's "
                    "advice determine whether follow-up is needed. The model "
                    "does not compare scans over time."
                ),
                "urgent_attention": _URGENT_CARE,
            },
            "specialists": {
                "radiologist": (
                    "Reviews the original scan and its full sequence set; "
                    "this is the key next step if a reliable imaging "
                    "interpretation is needed."
                ),
                "neurologist": (
                    "Can assess persistent neurological symptoms and "
                    "investigate causes that may not be represented by the "
                    "model's classes."
                ),
                "neurosurgeon": (
                    "Is involved only if a clinical finding warrants surgical "
                    "assessment; the No Tumor label alone is not a referral "
                    "indication."
                ),
                "neuro_oncologist_or_oncologist": (
                    "Is involved when a tumor diagnosis and the clinical "
                    "situation call for oncology expertise, not because of "
                    "this class label alone."
                ),
                "other_specialists": (
                    "A primary care clinician can coordinate evaluation and "
                    "refer to other specialists based on symptoms and the "
                    "radiologist's findings."
                ),
            },
        },
        "sources": ["nhs_brain_tumours", "nci_adult_cns"],
    },
}


def get_medical_module(category):
    """Return a copy so report generation never mutates shared reference text."""
    normalized = category.lower().replace(" ", "")
    if normalized not in MEDICAL_KNOWLEDGE:
        raise ValueError(f"Unsupported report category: {category}")
    return copy.deepcopy(MEDICAL_KNOWLEDGE[normalized])


def get_sources(category):
    module = get_medical_module(category)
    return [copy.deepcopy(SOURCES[source]) for source in module["sources"]]
