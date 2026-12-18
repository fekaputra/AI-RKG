# AIRISP prompt vocabulary (ontology commit 2448d9e)

## Element classes

- Data: Information that a process uses or produces, e.g. inputs, records, documents or outputs.
  - AudioData: Data in the form of sound, e.g. a voice recording.
  - GraphData: Data in the form of nodes and edges, e.g. a social network or a knowledge graph.
  - ImageData: Data in the form of an image. Use a subclass when the text says which kind.
    - Static2DImage: A still two-dimensional image, e.g. a photo or a scan.
    - Static3DImage: A still three-dimensional image, e.g. a volume scan or a point cloud.
  - InputData: Data that is provided as an input to the system.
  - Multimedia: One input or output that holds several kinds of data without a predetermined structure, e.g. a document with text and images.
  - NonPersonalData: Data that is not about a person, e.g. sensor readings of a machine or weather data.
    - AnonymisedData: Data that was about people but from which no person can be identified any more.
  - Output: Data that is produced as an output of the system.
  - PersonalData: Data about an identified or identifiable person.
    - PseudonymisedData: Personal data whose identifiers are replaced, so that the person can only be identified with extra information kept apart.
    - SensitivePersonalData: Personal data whose misuse can seriously harm the person, e.g. financial or location data.
      - SpecialCategoryPersonalData: Personal data in the special categories of GDPR Art. 9, e.g. health, biometric, genetic data, or racial or ethnic origin.
  - PredictionResult: An inference or prediction of an action, of data or of a decision, e.g. a risk score, a classification or a match.
  - StructuredData: Tabular data or other data with a predetermined structure, e.g. records of a database.
  - Text: Data in the form of text. Use a subclass when the text says which kind.
    - StructuredText: Text with a consistent, at least partly predetermined format, e.g. JSON, Markdown or code.
    - Token: Sub-word units of text, the result of a tokenisation done before the AI system.
    - UnstructuredText: Text without a consistent predetermined format, e.g. a prompt, an article or a chat message.
  - TimeSeriesData: Data points recorded over time where the time stamp matters, e.g. sensor readings.
  - TrainingData: Data involved in the training of an AI system or model.
  - VideoData: Data in the form of moving images, e.g. camera footage.
- Model: A representation that a process applies to input to infer something, built by training on data or by engineering knowledge.
  - NeuralNetwork: A model made of layers of connected artificial neurons whose weights are learned from data.
    - LLM: A large neural language model trained on large amounts of text, used to understand and generate language.
  - SemanticModel: A model built from explicit knowledge, e.g. an ontology, a knowledge base or a set of logical rules.
  - StatisticalModel: A model learned from data with statistical or classical machine learning methods, e.g. regression or a decision tree.
  - TrainedModel: A model that results from model training.
- Process: An activity that uses data or models and produces data or models.
  - Generate: A process that produces a model.
    - Engineer: Generating a model by people writing down knowledge, e.g. building an ontology or a rule base.
    - Train: Generating a model by learning from data.
  - Infer: Applying a model to input data to derive new information, e.g. a prediction, a decision or generated content.
    - ContentGeneration: Applying a generative model to produce new content.
    - Guardrail: Applying a model or a classifier to check the input or output of another model, and to block or change it when it is unsafe, e.g. a filter for prompt injection or unsafe output.
    - Planning: A model or agent deciding a sequence of actions to reach a goal.
    - Prediction: Applying a model to an input to estimate a value, class or score, e.g. risk prediction, classification or recognition.
    - Ranking: Applying a model to order items by relevance or priority.
  - Transform: Applying a function without a model to data, e.g. filtering, converting, looking up data or running a tool.
    - Anonymisation: Altering data irreversibly so that a person can no longer be identified, directly or indirectly.
    - DataPreparation: Preparing data, e.g. organising and transforming it to make it ready for use.
    - Pseudonymisation: Processing personal data so that it can no longer be attributed to a person without additional information that is kept apart.
    - Redaction: Removing sensitive information from data or a document.
- Agent: A person, organisation or AI agent that takes part in a process.

## Context values

- AutonomyLevel: `assistive` (Assistive Automation), `autonomous` (Autonomous), `conditional_automation` (Conditional Automation), `full_automation` (Full Automation), `high_automation` (High Automation), `not_automated` (Not Automated), `partial_automation` (Partial Automation)
- Capability: `audio_generation` (Audio Generation; under content_generation), `automatic_summarisation` (Automatic Summarisation), `biometric_identification` (Biometric Identification), `content_generation` (Content Generation), `emotion_recognition` (Emotion Recognition), `face_recognition` (Face Recognition), `image_classification` (Image Classification), `image_generation` (Image Generation; under content_generation), `machine_translation` (Machine Translation), `named_entity_recognition` (Named Entity Recognition), `natural_language_generation` (Natural Language Generation), `object_detection` (Object Detection), `profiling` (Profiling), `question_answering` (Question Answering), `speech_recognition` (Speech Recognition), `text_classification` (Text Classification), `video_generation` (Video Generation; under content_generation)
- DeploymentEnvironment: `cloud_location` (Cloud Location), `physical_environment` (Within Physical Environment), `public_space` (Public Space), `virtual_environment` (Within Virtual Environment)
- Domain: `accommodation_and_food_services` (Accommodation and food service activities), `activities_of_households` (Activities of households as employers; undifferentiated goods- and services-producing activities of households for own use), `administrative_and_support_services` (Administrative and support service activities), `agriculture_forestry_and_fishing` (Agriculture, forestry and fishing), `arts_and_entertainment` (Arts, entertainment and recreation), `construction` (Construction), `education` (Education), `electricity_and_gas_supply` (Electricity, gas, steam and air conditioning supply), `extraterritorial_organisations` (Activities of extraterritorial organizations and bodies), `financial_services` (Financial and insurance activities), `human_health_and_social_work` (Human health and social work activities), `information_and_communication` (Information and communication), `manufacturing` (Manufacturing), `mining_and_quarrying` (Mining and quarrying), `other_service_activities` (Other service activities), `professional_scientific_and_technical` (Professional, scientific and technical activities), `public_administration` (Public administration and defence; compulsory social security), `real_estate` (Real estate activities), `transportation_and_storage` (Transportation and storage), `water_supply_and_waste_management` (Water supply; sewerage, waste management and remediation activities), `wholesale_and_retail` (Wholesale and retail trade; repair of motor vehicles and motorcycles)
- LifecycleStage: `deployment` (Deployment), `design` (Design), `development` (Development), `inception` (Inception), `operation` (Operation), `retirement` (Retirement)
- RegulatoryContext: `eu_ai_act` (AI Act), `gdpr` (General Data Protection Regulation (GDPR))
- Stakeholder: `affected_group` (Human Subject), `ai_customer` (Customer; under ai_role), `ai_deployer` (Deployer; under ai_role), `ai_developer` (Developer; under ai_role), `ai_role` (Actor), `ai_subject` (Subject; under ai_role), `ai_user` (User; under ai_customer), `child` (Child; under vulnerable_person), `citizen` (Citizen; under affected_group), `consumer` (Consumer; under affected_group), `employee` (Employee; under affected_group), `job_applicant` (Job Applicant; under affected_group), `patient` (Patient; under affected_group), `student` (Student; under affected_group), `vulnerable_person` (Vulnerable Human; under affected_group)
- Task: `clustering` (Clustering), `future_state_prediction` (Future State Prediction), `generation` (Generation; grouping node, only as `broader`), `generation_creation` (Generation-Creation; under generation; grouping node, only as `broader`), `generation_creation_audio_data` (Generation-Creation-Audio Data; under generation_creation), `generation_creation_graph_data` (Generation-Creation-Graph Data; under generation_creation), `generation_creation_multimedia` (Generation-Creation-Multimedia; under generation_creation), `generation_creation_static_2d_image` (Generation-Creation-Static 2D Image; under generation_creation), `generation_creation_static_3d_image` (Generation-Creation-Static 3D Image; under generation_creation), `generation_creation_structured_data` (Generation-Creation-Structured Data; under generation_creation), `generation_creation_structured_text` (Generation-Creation-Structured Text; under generation_creation), `generation_creation_time_series_data` (Generation-Creation-Time-Series Data; under generation_creation), `generation_creation_token` (Generation-Creation-Token; under generation_creation), `generation_creation_unstructured_text` (Generation-Creation-Unstructured Text; under generation_creation), `generation_creation_video_data` (Generation-Creation-Video Data; under generation_creation), `generation_transformation` (Generation-Transformation; under generation; grouping node, only as `broader`), `generation_transformation_audio_data` (Generation-Transformation-Audio Data; under generation_transformation), `generation_transformation_graph_data` (Generation-Transformation-Graph Data; under generation_transformation), `generation_transformation_multimedia` (Generation-Transformation-Multimedia; under generation_transformation), `generation_transformation_static_2d_image` (Generation-Transformation-Static 2D Image; under generation_transformation), `generation_transformation_static_3d_image` (Generation-Transformation-Static 3D Image; under generation_transformation), `generation_transformation_structured_data` (Generation-Transformation-Structured Data; under generation_transformation), `generation_transformation_structured_text` (Generation-Transformation-Structured Text; under generation_transformation), `generation_transformation_time_series_data` (Generation-Transformation-Time-Series Data; under generation_transformation), `generation_transformation_token` (Generation-Transformation-Token; under generation_transformation), `generation_transformation_unstructured_text` (Generation-Transformation-Unstructured Text; under generation_transformation), `generation_transformation_video_data` (Generation-Transformation-Video Data; under generation_transformation), `identification` (Identification), `labelling` (Labelling; grouping node, only as `broader`), `labelling_binary` (Labelling: Binary; under labelling), `labelling_multi_class` (Labelling: Multi-Class; under labelling), `ranking` (Ranking), `regression` (Regression), `retrieval` (Retrieval), `segmentation` (Segmentation)

## Capabilities (hasCapability, not an application context)

- `audio_generation` (Audio Generation): Producing audio, including synthetic speech.
- `automatic_summarisation` (Automatic Summarisation): Shortening a portion of content such as text while keeping the important meaning.
- `biometric_identification` (Biometric Identification): Identifying people from physical or behavioural characteristics.
- `content_generation` (Content Generation): Producing new content of any kind (text, images, audio, video, code).
- `emotion_recognition` (Emotion Recognition): Inferring emotions or intentions of people from their data.
- `face_recognition` (Face Recognition): Identifying or verifying people from images of their faces.
- `image_classification` (Image Classification): Assigning images to categories.
- `image_generation` (Image Generation): Producing images.
- `machine_translation` (Machine Translation): Translating text or speech from one language into another.
- `named_entity_recognition` (Named Entity Recognition): Identifying names of people, organisations, places and other entities in text.
- `natural_language_generation` (Natural Language Generation): Converting data that carries meaning into natural language.
- `object_detection` (Object Detection): Locating and identifying objects in images, video or sensor data.
- `profiling` (Profiling): Constructing a profile of a person or a group of people.
- `question_answering` (Question Answering): Answering questions posed in natural language, from documents, knowledge sources or a model.
- `speech_recognition` (Speech Recognition): Converting spoken language into text.
- `text_classification` (Text Classification): Assigning texts to categories, e.g. content moderation or hate-speech detection.
- `video_generation` (Video Generation): Producing video.

## Stakeholders

`affected_group` (Human Subject), `ai_customer` (Customer), `ai_deployer` (Deployer), `ai_developer` (Developer), `ai_role` (Actor), `ai_subject` (Subject), `ai_user` (User), `child` (Child), `citizen` (Citizen), `consumer` (Consumer), `employee` (Employee), `job_applicant` (Job Applicant), `patient` (Patient), `student` (Student), `vulnerable_person` (Vulnerable Human)
