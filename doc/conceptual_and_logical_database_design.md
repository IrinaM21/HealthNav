# PT1-Stage 2: Conceptual and Logical Database Design

## 1: [UML diagram](./uml_diagram.pdf)

## 2 & 3: Entity, relationship assumptions + requirements

### Entities

#### 1. **User**
Modeling User as its own entity allows the application to handle authentication and group multiple requests, visit history, and allocations to a user account

Attributes:
- user_id INT
- email VARCHAR(100)
- password_hash VARCHAR(255)

#### 2: **HealthcareRequest**
To successfully match the user to a healthcare center, we need to represent the request as an entity. Each request is a set of attributes (below). They are distinguishable by request_id, which we use to avoid conflicts between requests.

Attributes:
- request_id: INT
- max_distance: DECIMAL(5,2) 
- timestamp: DECIMAL(16,6)
- zip_code: VARCHAR (10)
- city: VARCHAR (100)
- state: VARCHAR (100) 
- preferred_facility_type: VARCHAR(30)
- insurance_status: VARCHAR(20)
- required_care: VARCHAR(100)

#### 3: **Allocation**
An allocation matches a specific request with a chosen facility and making allocation an entity successfully tracks match states. It exists only when the user picks a facility, so its columns would be NULL on requests with no pick.

Attributes:
- allocation_id INT
- status VARCHAR(20)
- allocated_at DECIMAL(16,6) 

#### 4: **VisitLog**
VisitLog tracks real time events with changing statuses and timestamps, which are used to estimate the facility wait time. It is separate from Allocation because an allocation exists before the visit, and has no visit if the user decides not to go ahead, so those columns would be NULL on such rows.

Attributes:
- visit_id INT 
- start_timestamp DECIMAL(16,6) 
- end_timestamp DECIMAL(16,6) 
- status VARCHAR(20)

#### 5: **Feedback**
Users can optionally rate a facility and add comments after a visit ends or is cancelled. Most allocations never get feedback, so a separate entity avoids mostly-NULL columns on Allocation. It attaches to Allocation because a cancelled allocation can still get feedback.
Attributes:
- feedback_id INT
- submitted_at DECIMAL(16,6)
- ratings INT
- comments VARCHAR(500)

#### 6: **Facility**
We made Facility into its own entity to prevent data duplication and update anomalies from the physical and geographical properties that will be matched across many allocations and visits. Facility is also the shared supertype of Hospital and HealthCenter, which keeps what they have in common in one place. 

Attributes:
- facility_id INT
- latitude DECIMAL(9,6)
- longitude DECIMAL(9,6)
- facility_name VARCHAR(255)
- address VARCHAR(255)
- city VARCHAR (100)
- state VARCHAR(100)
- zip_code VARCHAR(10)
- facility_type VARCHAR(20)

#### 7: **Hospital**
This entity contains hospital-only information (beds, type, emergency services, CMS rating).  This is separate from the common attributes that Hospital shares with HealthCenter and it is a subclass of Facility.

Attributes:
- number_of_beds INT
- hospital_type VARCHAR(50)
- emergency_services Boolean
- cms_rating INT

#### 8: **HealthCenter**
Health Center is its own entity because as with Hospitals, it would contain essential information that users should know before heading to the centers. This includes knowing the operating hours and the location in which the medical aid can be provided. This is separate from the common attributes that HealthCenter shares with Hospital, and it is a subclass of Facility. 

Attributes:
- operating_hours_per_week INT
- health_center_type VARCHAR(50)

### Relationships

#### 1: **(User)<----> (HealthcareRequest)**

Each User makes a HealthcareRequest when they are using the application to get assistance for a particular healthcare need.
A single user can make multiple healthcare requests, since we want to assist with all of a user's healthcare needs, including regular primary care, not only one-time ones, but also the user is not required to make a HealthcareRequest. A HealthcareRequest corresponds to exactly one user, because a request is submitted from a signed-in account and holds that user's own preferences (ZIP code, insurance status, distance), so it cannot belong to two users or to none.

So the cardinality of this relationship is (1, 0..*).

#### 2: **(HealthcareRequest)<----> (Allocation)**

We want to allocate one and only one healthcare request at a time. This allows us to avoid conflicts between user requests and store feedback for each allocation downstream without exposing the user id. But a user can also not choose a facility, so not all requests need to have allocations. This means each HealthcareRequest corresponds to at most one Allocation, and each Allocation corresponds to exactly one HealthcareRequest.

So the cardinality of this relationship is (1, 0..1).

#### 3: **(Facility)<----> (Allocation)**

We want facilities to be selected and assigned across various user matching based on proximity and capacity. A facility can be selected for multiple allocations across different user requests but a single allocation represents a recommendation of one target facility the user chooses.

So the cardinality of this relationship is (1, 0..*).

#### 4: **(Allocation)<----> (VisitLog)**

When a user confirms a selected facility, the application creates a visit log. Active visit logs per facility give its current load, which is used to estimate queue wait times. Each VisitLog belongs to exactly one Allocation, and an Allocation has at most one VisitLog: none if the user decides not to go ahead, and never two, because restarting means a new request and a new allocation.

So the cardinality of this relationship is (1, 0..1).

#### 5: **(Allocation)<----> (Feedback)**

After a visit ends or is cancelled, the user can leave a rating and optional comments about the facility they were allocated to. Each allocation can have at most one feedback entry (the user can edit it if their opinion changes), and each feedback entry belongs to exactly one allocation. 

So the cardinality of this relationship is (1, 0..1).

#### 6: **(Facility)<-→ (Hospital)**

We want to be able to store hospital attributes without creating empty fields across facilities. A facility can be at most 1 hospital entry and each hospital corresponds to 1 facility record. Hospital is a subclass of Facility, and the generalization is {disjoint, complete}: disjoint means a facility cannot be both a hospital and a health center, and complete means every facility must be one of the two.

So the cardinality of this relationship is (1, 0..1).

#### 7: **(Facility)<-→ (HealthCenter)**

We want to capture specific outpatient attributes for health centers. A facility can be at most 1 health center entity and each health center corresponds to exactly 1 facility record. HealthCenter is a subclass of Facility, and the generalization is {disjoint, complete}: disjoint means a facility cannot be both a hospital and a health center, and complete means every facility must be one of the two.

So the cardinality of this relationship is (1, 0..1).

## 4: [Normalization]

We chose BCNF decomposition to normalize our table. Below we describe this process applied to each relation to show that the resulting relations are normal, following BCNF (and by extension, 3NF, 2NF, 1NF).

**User → user_id, email, password_hash**

**Functional Dependencies:**
- user_id → email, password_hash
- email → user_id, password_hash
  
**Closures:**
- {user_id}+ = {user_id, email, password_hash}, which is all attributes, so it is a superkey.
- {email}+ = {email, user_id, password_hash}, which is all attributes, so it is a superkey.

**Candidate keys:** user_id, email

**Primary key:** user_id.

**Reason it is in Normalized State:**

Further decomposition is not possible. Although email →  user_id, since email also is a candidate key, the table is in BCNF.

**HealthcareRequest → request_id, user_id, max_distance, timestamp, zip_code, city, state, preferred_facility_type, insurance_status, required_care**

**Functional Dependencies:**
- request_id → user_id, max_distance, timestamp, zip_code, city, state, preferred_facility_type, insurance_status, required_care
- zip_code → city, state
  
**Closure:**
- {request_id}+ = {request_id, user_id, max_distance, timestamp, zip_code, city, state, preferred_facility_type, insurance_status, required_care}, which are all attributes, so it is the key.
- {zip_code}+ = {zip_code, city, state}, which is not all attributes, so zip_code is not a superkey. This violates 3NF and BCNF.
  
**Candidate key:** request_id

**Primary key:** request_id. No combination of natural attributes uniquely identifies a request. The same user can submit identical preferences twice, even in the same ZIP code.

Since zip_code is not a superkey (many requests can share one ZIP code), so BCNF is violated.

To handle this, we create a new table ZipCode(zip_code, city, state). city and state are removed from HealthcareRequest, and zip_code becomes a foreign key to ZipCode.

- ZipCode → zip_code, city, state
  
  **Functional Dependencies:**
  
  zip_code → city, state
  
  **Closure:**

  {zip_code}+ = {zip_code, city, state}, which is all attributes, so it is a superkey.

  **Primary Key:** zip_code
  
  **Reason it is in Normalized State:**
  
  This is in BCNF, because its only determinant, zip_code, is a superkey.
  
  **HealthcareRequest –> request_id, user_id, max_distance, timestamp, zip_code, preferred_facility_type,
  insurance_status, required_care**
  
  **Functional Dependencies:**

  request_id → user_id, max_distance, timestamp, zip_code, preferred_facility_type, insurance_status, required_care

  **Closure:**

  {request_id}+ = {request_id, user_id, max_distance, timestamp, zip_code, preferred_facility_type, insurance_status,     required_care}, which are all attributes, so it is a superkey.
  
  **Primary Key:** request_id

  **Reason it is in Normalized State:**

  This is in BCNF, because its only determinant, request_id, is a superkey. zip_code is now a foreign key to ZipCode     and no longer determines any other column in this table.

**Facility → facility_id, latitude, longitude, facility_name, address, city, state, zip_code, facility_type**

**Functional Dependencies:**
- facility_id → latitude, longitude, facility_name, address, city, state, zip_code, facility_type
- zip_code → city, state (assumption: each ZIP code maps to exactly one city and one state)

**Closure:**
- {facility_id}+ = {facility_id, latitude, longitude, facility_name, address, city, state, zip_code, facility_type}, which are all attributes, so it is the key.
- {zip_code}+ = {zip_code, city, state}, which is not all attributes, so zip_code is not a superkey.

**Candidate key:** facility_id. Its closure is every attribute in the table, so it is the only key. 

The left side zip_code is not a superkey of Facility, because many facilities can share one ZIP code. Thus BCNF is violated.

To normalize this we will decompose this table into two.
- **ZipCode(zip_code, city, state)**

  **Functional Dependencies:**

  zip_code → city, state

  **Closure:**

  {zip_code}+ = {zip_code, city, state}, which is all attributes, so it is a superkey.

  **Primary Key:** zip_code
  
  **Reason it is in Normalized State:**

  This is in BCNF, because its only determinant, zip_code, is a superkey.


- **Facility(facility_id, latitude, longitude, facility_name, address, zip_code, facility_type)**

  **Functional Dependency:**

  facility_id → latitude, longitude, facility_name, address, zip_code, facility_type

  **Closure:**

  {facility_id}+ = {facility_id, latitude, longitude, facility_name, address, zip_code, facility_type}, which are all
  attributes, so it is a superkey.

  **Primary Key:** facility_id

  **Reason it is in Normalized State:**

  The table is in BCNF because city and state were moved out, so facility_id is the only determinant, and it is a        superkey. zip_code is now a foreign key to ZipCode and no longer determines any other column in this table.


**Hospital → facility_id, number_of_beds, cms_rating, hospital_type, emergency_services**

**Functional Dependencies**
- facility_id → number_of_beds, cms_rating, hospital_type, emergency_services

**Closure:**
- {facility_id}+ = {facility_id, number_of_beds, cms_rating, hospital_type, emergency_services}, which are all
  attributes, so it is the key. 

**Candidate key:** facility_id

**Primary key:** facility_id (also a foreign key to Facility). A hospital is a facility, so it shares the facility's identity.

**Reason it is in Normalized State:**

Further decomposition is not possible. There is only one candidate key. Since there are no remaining dependencies that violate BCNF, Hospital follows BCNF.

**HealthCenter → facility_id, operating_hours_per_week, health_center_type**

**Functional Dependencies:**
- facility_id → operating_hours_per_week, health_center_type
  
**Closure:**
- {facility_id}+ = {facility_id, operating_hours_per_week, health_center_type}, which is all attributes, so it is the
  key. 

**Candidate key:** facility_id

**Primary key:** facility_id (also a foreign key to Facility). The health center is a facility and shares its identity, and each facility has at most one health-center row.

**Reason it is in Normalized State:**

Further decomposition is not possible. There is only one candidate key. Since there are no remaining dependencies that violate BCNF, HealthCenter follows BCNF.


**Allocation → allocation_id, request_id, facility_id, allocated_at, status**

**Functional Dependencies:**
- allocation_id → request_id, facility_id, allocated_at, status
- request_id → allocation_id, facility_id, allocated_at, status

**Closure:**
- {allocation_id}+ = {allocation_id, request_id, facility_id, allocated_at, status}, which is all attributes, so it is a superkey.
- {request_id}+ = {request_id, allocation_id, facility_id, allocated_at, status}, which is all attributes, so it is a superkey.

**Candidate keys:** allocation_id, request_id

**Primary key:** allocation_id

**Reason it is in Normalized State:**

Further decomposition is not possible. Although request_id →  allocation_id, since request_id is a candidate key, is in BCNF.

**Feedback → feedback_id, allocation_id, submitted_at, ratings, comments**

**Functional Dependencies:**
- feedback_id → allocation_id, submitted_at, ratings, comments
- allocation_id → feedback_id, submitted_at, ratings, comments

**Closure:**
- {feedback_id}+ = {feedback_id, allocation_id, submitted_at, ratings, comments}, which is all attributes, so it is a
  superkey.
- {allocation_id}+ = {allocation_id, feedback_id, submitted_at, ratings, comments}, which is all attributes, so it is
  a superkey.

**Candidate keys:** feedback_id, allocation_id

**Primary key:** feedback_id.

**Reason it is in Normalized State:**

Further decomposition is not possible. Although allocation_id→feedback_id, since allocation_id is a candidate key, is in BCNF.

**VisitLog → visit_id, allocation_id, start_timestamp, end_timestamp, status**

**Functional Dependencies:**
- visit_id → allocation_id, start_timestamp, end_timestamp, status
- allocation_id → visit_id, start_timestamp, end_timestamp, status

**Closure:**
- {visit_id}+ = {visit_id, allocation_id, start_timestamp, end_timestamp, status}, which are all attributes, so it is a
  superkey.
- {allocation_id}+ = {allocation_id, visit_id, start_timestamp, end_timestamp, status}, which are all attributes, so it is
  a superkey.

**Candidate keys:** visit_id, allocation_id

**Primary key:** visit_id.

**Reason it is in Normalized State:**

Further decomposition is not possible. Although allocation_id→visit_id, since allocation_id is a candidate key, is in BCNF.

The normalized UML diagram is here: [normalized_uml.pdf](./normalized_uml.pdf)

Updated relations after normalization based on the uml diagram:

ZipCode : zip_code VARCHAR(10), city VARCHAR(100), state VARCHAR(100). The city and state depend on the ZIP code.

**(ZipCode)<----> (HealthcareRequest):** each request is made from exactly one ZIP code, and a ZIP code can have many requests or none. Cardinality (1, 0..*).

**(ZipCode)<----> (Facility):** each facility is located in exactly one ZIP code, and a ZIP code can have many facilities or none. Cardinality (1, 0..*).

**The rest of the relations remain the same, as they were determined to already follow BCNF.**

## 5: UML -> [relational schema](./normalized_uml.pdf)

1. ZipCode(zip_code:VARCHAR(10) [PK], city:VARCHAR(100) [NOT NULL], state:VARCHAR(100) [NOT NULL])
2. User(user_id:INT [PK], email:VARCHAR(100) [UNIQUE, NOT NULL], password_hash:VARCHAR(255) [NOT NULL])
3. HealthcareRequest(request_id:INT [PK], user_id:INT [FK to User.user_id, NOT NULL], max_distance:DECIMAL(5,2), timestamp:DECIMAL(16,6), zip_code:VARCHAR(10) [FK to ZipCode.zip_code, NOT NULL], preferred_facility_type:VARCHAR(30), insurance_status:VARCHAR(20), required_care:VARCHAR(100))
4. Facility(facility_id:INT [PK], latitude:DECIMAL(9,6), longitude:DECIMAL(9,6), facility_name:VARCHAR(255), address:VARCHAR(255), zip_code:VARCHAR(10) [FK to ZipCode.zip_code, NOT NULL], facility_type:VARCHAR(20))
5. Hospital(facility_id:INT [PK, FK to Facility.facility_id], number_of_beds:INT, cms_rating:INT, hospital_type:VARCHAR(50), emergency_services:BOOLEAN)
6. HealthCenter(facility_id:INT [PK, FK to Facility.facility_id], operating_hours_per_week:INT, health_center_type:VARCHAR(50))
7. Allocation(allocation_id:INT [PK], request_id:INT [FK to HealthcareRequest.request_id, UNIQUE, NOT NULL], facility_id:INT [FK to Facility.facility_id, NOT NULL], allocated_at:DECIMAL(16,6), status:VARCHAR(20))
8. Feedback(feedback_id:INT [PK], allocation_id:INT [FK to Allocation.allocation_id, UNIQUE, NOT NULL], submitted_at:DECIMAL(16,6), ratings:INT, comments:VARCHAR(500))
9. VisitLog(visit_id:INT [PK], allocation_id:INT [FK to Allocation.allocation_id, UNIQUE, NOT NULL], start_timestamp:DECIMAL(16,6), end_timestamp:DECIMAL(16,6), status:VARCHAR(20))
