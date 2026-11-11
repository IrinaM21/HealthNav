# PT1-Stage 3: Database Design

## Part 1
## GCP MySQL Database Connection

The following screenshot demonstrates a successful connection
to our Google Cloud SQL MySQL 8.0 instance.

![GCP MySQL Connection](../doc/gcp_mysql_connection.png)
### Tables and Views(DDL)

```
CREATE TABLE 
  health.user (
    user_id INT PRIMARY KEY,
    email VARCHAR(255) NOT NULL, 
    password_hash VARCHAR(255) NOT NULL
  ); 
  
```
```
CREATE TABLE 
  health.healthcare_request (
    request_id INT PRIMARY KEY,
    user_id INT NOT NULL,
    max_distance DECIMAL(5,2),
    requested_at DECIMAL(16,6),
    zip_code CHAR(5) NOT NULL, 
    preferred_facility_type VARCHAR(30),
    insurance_status VARCHAR(20),
    required_care VARCHAR(100),
    latitude DECIMAL(9,6),
    longitude DECIMAL(9,6),
    FOREIGN KEY (user_id) REFERENCES health.user(user_id) ON DELETE CASCADE,
    FOREIGN KEY (zip_code) REFERENCES health.ZipCode(zip_code)
  );
  
```
```
CREATE TABLE
  health.allocations ( 
    allocation_id INT PRIMARY KEY AUTO_INCREMENT,
    request_id INT,
    facility_id INT,
    allocated_at DECIMAL(16,6),
    status VARCHAR(20),
    FOREIGN KEY (request_id) REFERENCES health.healthcare_request(request_id),
    FOREIGN KEY (facility_id) REFERENCES health.facilities(id)
    );
  
```
```
CREATE TABLE 
health.general_hospital_info (
	facility_id INT PRIMARY KEY,
	facility_name VARCHAR(255),
	address VARCHAR(255),
	zip_code CHAR(5),
	emergency_services BOOLEAN,
	cms_rating INT NULL,
	FOREIGN KEY (zip_code) REFERENCES health.ZipCode(zip_code)
);
  
```
```
CREATE TABLE 
health.hospital_info (
	id INT PRIMARY KEY,
  latitude DECIMAL(9,6), 
  longitude DECIMAL(9,6),
	facility_name VARCHAR(255), 
  address VARCHAR(255), 
  city VARCHAR(255), 
  state VARCHAR(10), 
  zipcode CHAR(5), 
  hospital_type VARCHAR(225), 
  number_of_beds INT
); 
  
```
```
CREATE TABLE 
health.timely_effective_care (
  quality_id INT PRIMARY KEY AUTO_INCREMENT,
	facility_id INT,
  facility_name VARCHAR(255),
	address VARCHAR(255),
	zip_code CHAR(5),
  FOREIGN KEY (facility_id) REFERENCES health.general_hospital_info(facility_id) ON DELETE CASCADE
); 
  
```
```
CREATE TABLE health.hospital_info_care AS
  SELECT
  g.facility_id, 
  g.facility_name, 
  g.address, 
  g.zip_code, 
  g.emergency_services, 
  g.cms_rating
  FROM health.general_hospital_info g INNER JOIN health.timely_effective_care t ON (g.facility_id = t.facility_id)
  GROUP BY g.facility_id; 
  
```
```
CREATE TABLE hospitals AS
  SELECT 
    h1.facility_id,
    h1.facility_name,
    h1.address,
    h1.zip_code, 
    h1.emergency_services, 
    h1.cms_rating, 
    h2.latitude,
    h2.longitude,
    h2.hospital_type, 
    h2.number_of_beds
  FROM hospital_info_care h1 INNER JOIN hospital_info h2 ON (h1.facility_name = h2.facility_name);
  
```
```
CREATE TABLE 
health.healthcenters (
  health_center_number INT PRIMARY KEY AUTO_INCREMENT, 
  health_center_name VARCHAR(225),
  -- not used i.e. for join 
	-- health_center_number INT,
	operating_hours_per_week INT,
	health_center_type VARCHAR(50),
	address VARCHAR(255),
	city VARCHAR(255),
	state VARCHAR(10), 
  latitude DECIMAL(9,6), 
  longitude DECIMAL(9,6),
  zip_code CHAR(5),
  FOREIGN KEY (zip_code) REFERENCES health.ZipCode(zip_code)
); 
  
```
```
CREATE TABLE health.facilities AS
  SELECT
  'Hospital' AS facility_type,
  h0.hospital_type AS facility_subtype,
	h0.facility_id,
	h0.facility_name, 
	h0.address,
	h0.zip_code,
	h0.emergency_services,
	h0.cms_rating,
	number_of_beds,
	NULL AS operating_hours_per_week, 
	h0.latitude,
	h0.longitude
  FROM health.hospitals h0
UNION 
  SELECT
  'HealthcareCenter' AS facility_type,
  h1.health_center_type AS facility_subtype,
	h1.health_center_number AS facility_id,
	h1.health_center_name AS facility_name,
	h1.address,
	h1.zip_code,
	NULL AS emergency_services,
	NULL AS cms_rating, 
	NULL AS number_of_beds, 
	h1.operating_hours_per_week,
	h1.latitude, 
	h1.longitude
  FROM health.healthcenters h1; 
  
```
```
-- facility_id is not unique after the UNION (hospital facility_ids --> add a surrogate primary key facilities.id
-- (allocations.facility_id references this column.)
ALTER TABLE health.facilities
  ADD COLUMN id INT NOT NULL AUTO_INCREMENT PRIMARY KEY;
```
```
CREATE TABLE
  health.feedback ( 
    feedback_id INT PRIMARY KEY AUTO_INCREMENT,
    allocation_id INT,
    ratings INT,
    submitted_at DECIMAL(16,6),
    comments VARCHAR(500),
    FOREIGN KEY (allocation_id) REFERENCES health.allocations(allocation_id) ON DELETE CASCADE
    );
  
```
```
CREATE TABLE 
health.ZipCode (
    zip_code  CHAR(5)       PRIMARY KEY,
    city      VARCHAR(100)  NOT NULL,
    state     CHAR(2)       NOT NULL,
    CONSTRAINT chk_zip_format CHECK (zip_code REGEXP '^[0-9]{5}$')
);
  
```
```
CREATE OR REPLACE VIEW health.rec_list AS -- create view using sort_match_amount for wait time adv query)
-- distance pref is always met (tmp1); +1 only if a required-care match exists in tmp2
-- (COUNT(*) would count unmatched LEFT JOIN rows as 1)
SELECT tmp1.facility_name, 1 + (COUNT(tmp2.facility_name) > 0) as num_prefs_met, tmp1.d

FROM
-- distance check
(SELECT f.facility_name,
      -- using built-in MySQL distance formula (faster + cleaner than haversine by hand)
      -- calculate in advance so we can sort with it
       ST_Distance_Sphere(
           POINT(f.longitude, f.latitude),
           POINT(h.longitude, h.latitude)
           -- convert from meters to miles
       ) / 1609.344 AS d
-- use lat, long of h, f zip codes to get distances
FROM healthcare_request h, facilities f
-- allocated (earliest) healthcare request x facilities
WHERE h.requested_at <= ALL(SELECT h1.requested_at FROM healthcare_request h1)
      AND h.max_distance >= ST_Distance_Sphere(
          POINT(f.longitude, f.latitude),
          POINT(h.longitude, h.latitude)
      ) / 1609.344
ORDER BY d
) as tmp1

-- keep duplicates for accurate pref match count
LEFT JOIN

-- required care check (draft)
(SELECT f.facility_name
FROM healthcare_request h, facilities f
WHERE h.requested_at <= ALL(SELECT h1.requested_at FROM healthcare_request h1) AND (h.required_care LIKE 
-- required care is similar to facility name (i.e. name contains the speciality)
CONCAT('%', f.facility_name, '%')
  OR (h.required_care LIKE '%urgent%' AND f.facility_type = 'Hospital' AND f.emergency_services))
) as tmp2

ON tmp1.facility_name = tmp2.facility_name
-- to count facility_name appearances
GROUP BY tmp1.facility_name, tmp1.d
ORDER BY num_prefs_met DESC, tmp1.d;
```
```
CREATE TABLE health.visit_log (
    visit_id INT AUTO_INCREMENT PRIMARY KEY,
    allocation_id INT NOT NULL UNIQUE,
    start_timestamp DECIMAL(16,6) NOT NULL,
    end_timestamp DECIMAL(16,6),
    status ENUM('active', 'completed') NOT NULL DEFAULT 'active',
    CONSTRAINT fk_visit_alloc
        FOREIGN KEY (allocation_id)
        REFERENCES health.allocations(allocation_id)
        ON DELETE CASCADE,
    CONSTRAINT chk_visit_times
        CHECK (
            end_timestamp IS NULL
            OR end_timestamp >= start_timestamp
        ),
    CONSTRAINT chk_visit_active
        CHECK (
            (status = 'active' AND end_timestamp IS NULL)
            OR
            (status = 'completed' AND end_timestamp IS NOT NULL)
        )
);
```
## Database Population and Row Count Verification

The database consists of 13 tables categorized based on their roles in the application. The main application tables are `facilities`, `ZipCode`, `user`, `healthcare_request`, `allocations`, `visit_log`, and `feedback`. The `facilities` table contains the consolidated healthcare facility dataset, while `ZipCode` provides geographical information to support location-based facility searches. The `user`, `healthcare_request`, `allocations`, `visit_log`, and `feedback` tables support the application's user management and facility allocation workflow. The `timely_effective_care`, `hospitals`, `healthcenters`, `hospital_info`, `hospital_info_care`, and `general_hospital_info` tables were used as source and intermediate datasets during data collection, preprocessing, and consolidation to derive the final `facilities` dataset. Exact row counts were verified using SQL `COUNT(*)` queries, with `ZipCode`, `facilities`, and `user` each containing more than 1,000 records, satisfying the data population requirement.

### Row Count Verification

The following screenshot shows the exact number of records in each database table, obtained using SQL `COUNT(*)` queries.

![Database Row Count Verification](counts_tables.png)

### Advanced Queries
#### Combine Hospital Info: `JOIN` + `GROUP BY`
This advanced query joins the general_hospital_info table with the timely_effective_care table using facility_id. The general hospital information table contains facility details, such as the facility name, address, zip code, emergency services availability, and overall hospital rating. The timely effective care table contains hospital care quality measures. Combining these datasets will help us identify and filter hospitals that include only facilities that have a corresponding record in the care quality dataset. This helps establish which hospitals have care quality information available, supporting our application’s goal to provide users with relevant information and hospitals that will meet their needs. The results of this query will then be joined with other hospital information containing additional attributes before being combined with the healthcare center records using a UNION to create our unified facilities table. 
```
EXPLAIN ANALYZE
  SELECT
  g.facility_id, 
  g.facility_name, 
  g.address, 
  g.zip_code, 
  g.emergency_services, 
  g.cms_rating
  FROM health.general_hospital_info g JOIN health.timely_effective_care t ON (g.facility_id = t.facility_id)
  GROUP BY g.facility_id;
  

```
![top 15 rows of results](./hospital_info.png)
#### Filter Facilities: `subquery` + `EXCEPT`
This advanced query returns the facilities that match the facility type that the user requests in their most recent healthcare request and excludes any facility the user already has an active allocation for. The first branch will select every facility whose type appears in the user’s most recent request with a subquery on the maximum requested_at. The second branch joins allocations, facilities, and healthcare_request to find facilities connected to the  user’s active allocations. The EXCEPT set operator removes the second set from the first so that the user is not recommended a facility the user is already at to keep the list free of duplicates before ranking and returning wait time. The nested subqueries on the latest request cannot be replaced by a join because they depend on an aggregate over the whole table. 
```
-- matches user's preferred type that have no current in progress allocation
-- EXCEPT for set difference, subquery for latest request

-- all facilities of the type user requests

-- for our future explain analyze
EXPLAIN ANALYZE

SELECT f.id, f.facility_name, f.facility_type, f.zip_code
FROM facilities f
-- from most recent request

WHERE f.facility_type IN (
  SELECT h.preferred_facility_type
  FROM healthcare_request h
  WHERE h.requested_at >= ALL (SELECT h1.requested_at FROM healthcare_request h1)
)

-- set difference removes everything in second half from the first half

EXCEPT

-- facilities user already has in a actice allocation

SELECT f.id, f.facility_name, f.facility_type, f.zip_code
FROM allocations a
-- link each allocation to each facility
 
JOIN facilities f on a.facility_id = f.id

-- link each allocation back to rest
-- tells us which user the allocation belongs to
-- TODO: confirm status value

JOIN healthcare_request h ON a.request_id = h.request_id
WHERE a.status = 'active'
-- only counts allocations that belong to the user who made the most recent request

AND h.user_id IN (SELECT h2.user_id
FROM healthcare_request h2
WHERE h2.requested_at >= ALL (SELECT h1.requested_at FROM healthcare_request h1))
-- sorts final result after except
-- no limit for now

-- return in order of facility name
ORDER BY facility_name;
  
```
#### Get Recommendation List: `LEFT JOIN` + `GROUP BY`
This advanced query returns the list of available facilities, sorted by the number of preferences matched [0,1,2] in descending order, breaking ties by distance. It selects every facility whose distance is within the preferred maximum distance from the heathcare_request currently being allocated (earliest according to timestamp), and every facility which meets the preferred / required type of care (for now, either the requested specialty is in the facility name, or it is a hospital which can provide the requested emergency care). LEFT JOIN combines the two, retaining duplicate facilities and grouping by facility_name and distance per entry, then sorting by COUNT(*) = num_prefs_met in descending order and distance. Finally, the facility names with their distances are returned.
```
-- list of available facilities, sorted by preference match DESC, break ties by distance
-- Using lat, long to get distance (no GMaps API w/in MySQL)

EXPLAIN ANALYZE
-- get facility names, prefs met ([0,2]), distances
SELECT tmp1.facility_name, COUNT(*) as num_prefs_met, tmp1.d

FROM
-- distance check
(SELECT f.facility_name,
      -- using built-in MySQL distance formula (faster + cleaner than haversine by hand)
      -- calculate in advance so we can sort with it
       ST_Distance_Sphere(
           POINT(f.longitude, f.latitude),
           POINT(h.longitude, h.latitude)
           -- convert from meters to miles
       ) / 1609.344 AS d
-- use lat, long of h, f zip codes to get distances
FROM healthcare_request h, facilities f
-- get 1 healthcare request (earliest - FIFO)
WHERE h.requested_at <= ALL(SELECT h1.requested_at FROM healthcare_request h1)
      AND h.max_distance >= ST_Distance_Sphere(
          POINT(f.longitude, f.latitude),
          POINT(h.longitude, h.latitude)
      ) / 1609.344
ORDER BY d
) as tmp1

LEFT JOIN

-- required care check (draft)
(SELECT f.facility_name
FROM healthcare_request h, facilities f
-- required care is similar to facility name (i.e. name contains the speciality)
WHERE h.requested_at <= ALL(SELECT h1.requested_at FROM healthcare_request h1) AND (h.required_care LIKE CONCAT('%', f.facility_name, '%')
  OR (h.required_care LIKE '%urgent%' AND f.facility_type = 'Hospital' AND f.emergency_services))
) as tmp2

ON tmp1.facility_name = tmp2.facility_name
-- to count facility_name appearances
-- TODO: use facility_id instead? does same facility_name appear in reasonable max_distance?
GROUP BY tmp1.facility_name, tmp1.d
ORDER BY num_prefs_met DESC, tmp1.d;
```
![top 15 rows of results ^](./rec_list_1.png)

#### Wait Time Per Recommended Facility: `JOIN` + `GROUP BY`

The below query calculates estimated waiting times for recommended facilities based on active visits (assume 15 minutes per visit, for now). The query output is sorted by active visits in descending order for demonstration, whereas the actual application uses ascending order to prioritize facilities with shorter waiting times.
```
SELECT r.facility_name, r.num_prefs_met, ROUND(r.d, 1) AS distance_miles,
       COUNT(v.visit_id) AS active_visits, COUNT(v.visit_id) * 15 AS est_wait_minutes
FROM health.rec_list r
JOIN facilities f ON f.facility_name = r.facility_name
LEFT JOIN allocations a ON a.facility_id = f.id
LEFT JOIN visit_log v IGNORE INDEX (allocation_id, idx_visit_alloc_st)
       ON v.allocation_id = a.allocation_id AND v.status = 'active'
GROUP BY r.facility_name, r.num_prefs_met, r.d
ORDER BY active_visits desc, r.num_prefs_met DESC, r.d
LIMIT 15;
```
![top 15 rows of wait time ^](./wait_time.png)

## Part 2

### EXPLAIN ANALYZE + INDEXING
#### Combine Hospital Info: `JOIN` + `GROUP BY`

Without no indexing (original results):
![no_indexing_results](./original_no_indexing.png)
1) create index facility_names on health.general_hospital_info(facility_name);
![first_index_results](./first_index_design1.png)
2) create index addresses_location on health.general_hospital_info(address);
![second_index_results](./second_index_design1.png)
3) create index facility_names on health.timely_effective_care(facility_name);
![third_index_results](./third_index_design1.png)

This advanced query joins the general_hospital_info table with the timely_effective_care table using facility_id. The general hospital information table contains facility details, such as the facility name, address, zip code, emergency services availability, and overall hospital rating. The timely effective care table contains hospital care quality measures. Combining these datasets will help us identify and filter hospitals that include only facilities that have a corresponding record in the care quality dataset. This helps establish which hospitals have care quality information available, supporting our application’s goal to provide users with relevant information and hospitals that will meet their needs. The results of this query will then be joined with other hospital information containing additional attributes before being combined with the healthcare center records using a UNION to create our unified facilities table.

To evaluate the effects of indexing on query performance, I tested indexes on facility_name and address in the general_hospital_info table and facility_name in the timely_effective_care table. I used EXPLAIN ANALYZE to measure query performance after each indexing design. The estimated cost for each index design remains to be 30,006. This suggests that the tested indexes did not reduce the estimated work required by the query. One possible explanation is how the query joins the tables using facility_id and does not filter records using any of the indexed attributes. This then results in those indexed attributes not downgrading or improving the cost performance in this query. In all, the cost of 30,006 is the best we can get with the index designs we tested out. 

#### Filter Facilities: `subquery` + `EXCEPT`

Baseline(no indexing): 
<img width="1081" height="288" alt="baseline" src="https://github.com/user-attachments/assets/23c0c511-9e39-4df4-ba46-0d8056c5db80" />
Top level cost: 1.72e+6

Index 1: idx_fac_type on facilities(facility_type):
<img width="1437" height="266" alt="index1" src="https://github.com/user-attachments/assets/04e8e177-11f8-4822-9384-c8be55f6c22f" />
Top level cost: 798910

Index 2: Idx_alloc on allocations(status, requested_id, facility_id)
<img width="1142" height="299" alt="index2" src="https://github.com/user-attachments/assets/c0f6afbd-fdc9-4818-8f08-7444ffb5cadd" />
Top level cost: 1.72e+6

Index 3: idx_user_time on healthcare_request(requested_at, user_id, preferred_facility_type):
<img width="1106" height="300" alt="index3" src="https://github.com/user-attachments/assets/e6d8e1a5-1e6b-4f17-87c0-d9cde30cf041" />
Top level cost: 315836

Query run: 
<img width="512" height="380" alt="unnamed-4" src="https://github.com/user-attachments/assets/30ae9f7e-52e3-4888-95ce-1825c874dd8d" />

This advanced query returns the facilities that match the facility type that the user requests in their most recent healthcare request and excludes any facility the user already has an active allocation for. The first branch will select every facility whose type appears in the user’s most recent request with a subquery on the maximum requested_at. The second branch joins allocations, facilities, and healthcare_request to find facilities connected to the  user’s active allocations. The EXCEPT set operator removes the second set from the first so that the user is not recommended a facility the user is already at to keep the list free of duplicates before ranking and returning wait time. The nested subqueries on the latest request cannot be replaced by a join because they depend on an aggregate over the whole table.



Index 1: idx_fac_type on facilities(facility_type) The cost dropped from about 1.72e+6 to 363,085. The full scan of facilities and the hash join were replace by a nested loop with an index lookup on facility_type. The runtime and number of rows was about the same as the baseline.

Index 2: Idx_alloc on allocations(status, requested_id, facility_id). The cost stayed at around 1.72e+6. The index used the existing request_id index on allocations. The allocation branch has no active rows right now so the branch returns zero rows. The index can't speed up the branch since no user has created any allocations yet.

Index 3: idx_user_time on healthcare_request(requested_at, user_id, preferred_facility_type). The cost dropped from about 1.72e+6 to about 315,836 and the row count dropped from 726,170 to 72,617. The indexing used a hash semijoin and read healthcare_request without a covering inex since all three columns the query needs are in the index. Since the table only has 50 rows the runtime gain is low.


Final choice: Keep idx_user_time and idx_fac_type since they gave the lowest cost when isolated. Since allocations are currently empty, the index can not change the cost until there are real active allocations and we can drop idx_alloc.

#### Get Recommendation List: `LEFT JOIN` + `GROUP BY`

This advanced query returns the list of available facilities, sorted by the number of preferences matched [0,1,2] in descending order, breaking ties by distance. It selects every facility whose distance is within the preferred maximum distance from the heathcare_request currently being allocated (earliest according to timestamp), and every facility which meets the preferred / required type of care (for now, either the requested specialty is in the facility name, or it is a hospital which can provide the requested emergency care). LEFT JOIN combines the two, retaining duplicate facilities and grouping by facility_name and distance per entry, then sorting by COUNT(*) = num_prefs_met in descending order and distance. Finally, the facility names with their distances are returned.

Baseline: no indexing
![baseline_command](./command-baseline-reclist.png)
![baseline_results](./results-baseline-reclist.png)
1) index on health.facilities(facility_name)
![first_index_command](./command-index1-reclist.png)
![first_index_results](./results-index1-reclist.png)
The top-level cost dropped from about 79.1e+9 to 21.6e+6. The full scan of facilities and the inner hash join to produce the required_care preference match were replaced by a nested loop with an index lookup on facility_name.
2) index on health.heathcare_request(requested_at)
![second_index_command](./command-index2-reclist.png)
![second_index_results](./results-index2-reclist.png)
The cost stayed at around 79.1e+9, although full table scans were replaced with index lookups on healthcare request's request_id. This is because the cost is dominated by the top-level cross joins for the two preference conditions joining facilities and healthcare_requests, rather than the scan for the earliest healthcare request: healthcare_requests is relatively small (50 rows, compared to 21908).
3) index on health.facilities(longitude)
![third_index_command](./command-index3-reclist.png)
![third_index_results](./results-index3-reclist.png)
The cost stayed at around 79.1e+9, although full table scans were replaced with index lookups on healthcare request's request_id. This is because the cost is dominated by the top-level cross joins for the two preference conditions joining facilities and healthcare_requests, rather than the distance calculations, which require longitude lookup.

Final choice: Keep index on health.facilities(facility_name) since it gave the lowest cost when isolated. 

#### Wait Time per Recommended Facility: `JOIN` + `GROUP BY`

### Baseline (no indexes)
![Baseline EXPLAIN ANALYZE](baseline_wait_time.png)

### Index 1: `idx_p2_fac_name` on `facilities(facility_name)`
![Index 1 EXPLAIN ANALYZE](wait_time_first_index.png)

### Index 2: `idx_p2_alloc_fac` on `allocations(facility_id)`
![Index 2 EXPLAIN ANALYZE](wait_time_second_index.png)

### Index 3: `idx_p2_visit_alloc_st` on `visit_log(allocation_id, status)`
![Index 3 EXPLAIN ANALYZE](wait_time_third_index.png)

| Run | Index tested | Cost | Change vs. baseline |
|---|---|---|---|
| 0 | None (baseline) | 65.9e+9 | n/a |
| 1 | `idx_p2_fac_name` on `facilities(facility_name)` | 34.5e+9 | About 48% lower |
| 2 | `idx_p2_alloc_fac` on `allocations(facility_id)` | 13.2e+9 | About 80% lower |
| 3 | `idx_p2_visit_alloc_st` on `visit_log(allocation_id, status)` | 1.32e+9 | About 98% lower |


 We selected the index on `visit_log(allocation_id, status)` because it gave the lowest cost, about 98% lower than the baseline. The query looks up each facility's allocations and then each allocation's active visits, so `allocation_id` is the join column and `status = 'active'` is the filter. The index covers both. Without it, MySQL read all of `visit_log` and built a hash table to match visits to allocations. With it, MySQL goes straight to the visit for each allocation and checks the status inside the index, without reading the table. This is the last join in the query, so the saving applies to every row that reaches it, which is why it gave the biggest drop. The index is not on a primary key, and both of its columns appear in the query.

The other two indexes helped less. `allocations(facility_id)` lowered the cost by about 80%, because it replaced a hash join over the whole `allocations` table with a lookup per facility. `facilities(facility_name)` lowered it by about 48%, the smallest drop, because it only speeds up the join between the `rec_list` view and `facilities`. The rest of the cost is inside the `rec_list` view, which computes `ST_Distance_Sphere` for every facility and matches names with `LIKE '%name%'`. That work is the same in every run, and a B-tree index cannot reduce it, so the indexes can only lower the cost of the joins around the view. This is why no index brings the cost much lower than the view's own cost, and why we chose the single index with the largest drop.
