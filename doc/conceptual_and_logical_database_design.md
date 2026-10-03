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
- city: VARCHAR (50)
- state: VARCHAR (50) 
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
- rating INT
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
- state VARCHAR(50)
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

## 4: [Normalization](./normalized_uml.pdf)

## 5: UML -> [relational schema](./schema.md)

