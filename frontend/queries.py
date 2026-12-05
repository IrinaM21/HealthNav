# misc utils
from utils import to_df, hash_password, fmt_ts, MINUTES_PER_VISIT, METERS_PER_MILE, FACILITY_TYPES, INSURANCE_OPTIONS

# --------------------------------------------------------------------------
#### Queries used in front end ####
# --------------------------------------------------------------------------

queries = {}

# --------------------------------------------------------------------------

# Get an existing user, for sign-in. LIMIT 1 just in case (should be unique <- front end validation)
queries["sign_in"] = "SELECT user_id, email FROM user WHERE user.email = %s AND user.password_hash = %s LIMIT 1;"

# Create a new user with the given user id, email, and password
queries["sign_up"] = "INSERT INTO user (user_id, email, password_hash) VALUES (%s, %s, %s);"

# Get the latest request of the user given
queries["user_latest_req"] = "SELECT * FROM healthcare_request WHERE user_id = %s ORDER BY requested_at DESC LIMIT 1;"

# On sign up, check if a user with this email exists 
# (email must be unique, per og design --> check email only, not password)
queries["user_exists"] = "SELECT 1 FROM user WHERE user.email = %s;"

# answers: when a new record is appended to end, what will be its id?
# expects int ids which are NOT auto increment. 
# (we do not need to update those, see insert_allocation)
queries["next_id_user"] = "SELECT COUNT(user_id) + 1 FROM user;"

queries["next_id_req"] = "SELECT COUNT(request_id) + 1 FROM healthcare_request;"

# Create a new healthcare request from the Find care form.
# params: (request_id, user_id, max_distance, requested_at, zip_code,
#          preferred_facility_type, insurance_status, required_care, latitude, longitude)
queries["insert_request"] = "INSERT INTO healthcare_request(request_id, user_id, max_distance, requested_at, zip_code, preferred_facility_type, insurance_status, required_care, latitude, longitude) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);"

# Calls stored procedure to validate zipcode, insert healthcare request, and return recommended facilities
# params: (request_id, user_id, max_distance, zip_code, preferred_facility_type,
#          insurance_status, required_care, latitude, longitude, requested_at)
queries["request_and_recommend"] = "CALL sp_request_and_recommend(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);"

# Fetch a single healthcare request (used to show "Why it matched").
# params: (request_id) -> one row, needs at least: max_distance, preferred_facility_type
queries["request_by_id"] = "SELECT * FROM healthcare_request WHERE request_id = %s;"

# The user's current active visit, with the facility it's at.
# params: (user_id) -> at most one row with columns: visit_id, start_timestamp,
#          allocation_id, facility_id, facility_name, address, zip_code, facility_type
queries["user_active_visit"] = """
    SELECT v.visit_id, v.start_timestamp, a.allocation_id,
           f.id AS facility_id, f.facility_name, f.address,
           f.zip_code, f.facility_type
    FROM visit_log v
    JOIN allocations a ON v.allocation_id = a.allocation_id
    JOIN healthcare_request h ON a.request_id = h.request_id
    JOIN facilities f ON a.facility_id = f.id
    WHERE h.user_id = %s
      AND v.status = 'active'
      AND a.status = 'active'
    LIMIT 1
"""

# Allocate the selected facility with status 'active'.
# params: (request_id, facility_id, allocated_at, status)
queries["insert_allocation"] = "INSERT INTO allocations (request_id, facility_id, allocated_at, status) VALUES (%s, %s, %s, 'active');"

# Start a visit log for a new allocation, with status 'active' (end_timestamp stays NULL).
# params: (allocation_id, start_timestamp, status)
queries["insert_visit"] = "INSERT INTO visit_log (allocation_id, start_timestamp, status) VALUES (%s, %s, 'active');"

# End visit: mark the visit log 'completed' and set its end time.
# params: (end_timestamp, visit_id)
queries["complete_visit"] = "UPDATE visit_log SET end_timestamp = %s, status = 'completed' WHERE visit_id = %s;"

# Cancel visit: remove the visit log row.
# params: (visit_id)
queries["delete_visit"] = "DELETE FROM visit_log WHERE visit_id = %s;"

# Update an allocation's status (called with 'completed' on visit end, 'cancelled' on cancel).
# params: (status, allocation_id)
queries["set_allocation_status"] = "UPDATE allocations SET status = %s WHERE allocation_id = %s;"

# Save feedback submitted after a visit ends.
# params: (allocation_id, ratings, submitted_at, comments)
queries["insert_feedback"] = "INSERT INTO feedback (allocation_id, ratings, submitted_at, comments) VALUES (%s, %s, %s, %s);"

# Keyword search over the user's previous visits (Visit history page).
# blank keyword returns all of the past visits
# params: (user_id, keyword x10) -> one row per visit with columns: visit_id, facility_name,
#          facility_type, address, start_timestamp, end_timestamp, status, ratings, comments
#          (ratings, comments are NULL if no feedback was left)
# left join feedback, because it's optional
# convert unix timestamp to str w FROM_UNIXTIME to use start/end time as keywords also
# ^ using DATE_FORMAT to search effectively, else time is in decimal, which is unintuitive for users
# order by start_timestamp DESC so active visit (no end yet) at the top, then latest-earliest
queries["visit_history"] = """
SELECT v.visit_id, f.facility_name, f.facility_type, f.address, v.start_timestamp, v.end_timestamp, v.status, fe.ratings, fe.comments
FROM visit_log v
JOIN allocations a ON v.allocation_id = a.allocation_id
JOIN healthcare_request h ON a.request_id = h.request_id
JOIN facilities f ON a.facility_id = f.id
LEFT JOIN feedback fe ON v.allocation_id = fe.allocation_id
WHERE user_id = %s AND 
(visit_id LIKE CONCAT('%%', %s, '%%') 
OR f.facility_name LIKE CONCAT('%%', %s, '%%')
OR f.facility_type LIKE CONCAT('%%', %s, '%%')
OR f.address LIKE CONCAT('%%', %s, '%%')
OR DATE_FORMAT(FROM_UNIXTIME(v.start_timestamp), '%%Y-%%m-%%d %%H:%%i') LIKE CONCAT('%%', %s, '%%')
OR DATE_FORMAT(FROM_UNIXTIME(v.end_timestamp), '%%Y-%%m-%%d %%H:%%i') LIKE CONCAT('%%', %s, '%%')
OR v.status LIKE CONCAT('%%', %s, '%%')
OR a.status LIKE CONCAT('%%', %s, '%%')
OR fe.ratings LIKE CONCAT('%%', %s, '%%')
OR fe.comments LIKE CONCAT('%%', %s, '%%'))
ORDER BY start_timestamp DESC;
"""

# advanced database feature (Stage 4.2): safe concurrent booking. merges old queries:
# queries["user_active_visit"], queries["wait_times"], queries["insert_allocation"], queries["insert_visit"]
# Steps: 
# (1) Check user's active visits
# (2) Check the current est wait time ^
# (3) Create a new allocation and visit only if a) no active visits,
#     b) wait time under 60 minutes
# uses dummy table DUAL for conditional (needs select w insert into)
# uses built-in SQL function LAST_INSERT_ID to simplify visit log insert
# returns booked (t or f), whether there's an active visit, and current est wait time
queries["safe_booking"] = """ 

SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;

START TRANSACTION;

SET @active_visits = 0;

SELECT COUNT(*) INTO @active_visits
FROM visit_log v
JOIN allocations a ON v.allocation_id = a.allocation_id
JOIN healthcare_request h ON a.request_id = h.request_id
WHERE h.user_id = (SELECT h1.user_id FROM healthcare_request h1 WHERE h1.request_id = %s) AND v.status = 'active' AND a.status = 'active'
GROUP BY h.user_id
FOR UPDATE;

SET @current_wait_time = 0;

SELECT COUNT(v.visit_id) * 15 INTO @current_wait_time
FROM facilities f 
LEFT JOIN allocations a ON a.facility_id = f.id
LEFT JOIN visit_log v ON v.allocation_id = a.allocation_id
WHERE v.status = 'active' and f.id = %s
GROUP BY f.id 
FOR UPDATE;

INSERT INTO allocations (request_id, facility_id, allocated_at, status)
SELECT %s, %s, %s, 'active' FROM DUAL
WHERE @active_visits = 0 and @current_wait_time < 60;

INSERT INTO visit_log (allocation_id, start_timestamp, status)
SELECT LAST_INSERT_ID(), %s, 'active' FROM DUAL
WHERE @active_visits = 0 and @current_wait_time < 60;

SELECT ROW_COUNT() > 0 as booked, @active_visits as active, @current_wait_time as wait;

COMMIT;
"""

# Combines Filter Facilities and Get Recommendation list.
# (Simplifies implementation, facilities should be filtered before generating recommendation list anyways)
queries["filtered_rec_list"] = """
SELECT tmp1.id, tmp1.facility_name, tmp1.facility_type, tmp1.facility_subtype, tmp1.address, tmp1.d,
tmp1.latitude, tmp1.longitude, 
1+(tmp2.id IS NOT NULL)+(tmp3.id IS NOT NULL) as num_prefs_met, COUNT(v.visit_id) AS active_visits, 
COUNT(v.visit_id) * 15 AS est_wait_minutes

FROM
(SELECT f.id, f.facility_name, f.facility_type, f.facility_subtype, f.address, f.latitude, f.longitude,
       ST_Distance_Sphere(
           POINT(f.longitude, f.latitude),
           POINT(h.longitude, h.latitude)
       ) / 1609.344 AS d
FROM healthcare_request h, facilities f
WHERE h.request_id = %s
      AND h.max_distance >= ST_Distance_Sphere(
          POINT(f.longitude, f.latitude),
          POINT(h.longitude, h.latitude)
      ) / 1609.344
ORDER BY d
) as tmp1

LEFT JOIN

(SELECT f.id, f.facility_name, f.facility_type, f.facility_subtype, f.address
FROM healthcare_request h, facilities f
WHERE h.request_id = %s AND (h.required_care LIKE 
CONCAT('%%', f.facility_name, '%%')
  OR (h.required_care LIKE '%%urgent%%' AND f.facility_type = 'Hospital' AND f.emergency_services))
) as tmp2 ON tmp1.id = tmp2.id

LEFT JOIN

(SELECT f.id, f.facility_name, f.facility_type, f.facility_subtype, f.address
FROM facilities f

WHERE f.facility_type COLLATE utf8mb4_general_ci IN(
  SELECT h.preferred_facility_type
  FROM healthcare_request h
  WHERE h.request_id = %s
)

-- set difference removes everything in second half from the first half

EXCEPT

-- facilities user already has in a actice allocation

SELECT f.id, f.facility_name, f.facility_type, f.facility_subtype, f.address
FROM allocations a
-- link each allocation to each facility
 
JOIN facilities f on a.facility_id = f.id

-- link each allocation back to rest
-- tells us which user the allocation belongs to
-- TODO: confirm status value

JOIN healthcare_request h ON a.request_id = h.request_id
WHERE a.status = 'active'
AND h.user_id COLLATE utf8mb4_general_ci IN (SELECT h2.user_id
FROM healthcare_request h2
WHERE h2.request_id = %s)
-- sorts final result after except

-- return in order of facility name
ORDER BY facility_name) as tmp3 ON tmp1.id = tmp3.id

LEFT JOIN allocations a ON a.facility_id = tmp1.id
LEFT JOIN visit_log v ON v.allocation_id = a.allocation_id AND v.status = 'active'

GROUP BY tmp1.id, tmp1.facility_name, tmp1.facility_type, tmp1.d, tmp1.latitude, tmp1.longitude
ORDER BY num_prefs_met DESC, tmp1.d
LIMIT %s;
"""

# --------------------------------------------------------------------------
#### Filter Facilities: `subquery` + `EXCEPT`
"""
This advanced query returns the facilities that match the facility type 
# that the user requests in their most recent healthcare request and excludes 
# any facility the user already has an active allocation for. The first branch 
# will select every facility whose type appears in the user’s most recent request 
# with a subquery on the maximum requested_at. The second branch joins allocations, 
# facilities, and healthcare_request to find facilities connected to the  user’s 
# active allocations. The EXCEPT set operator removes the second set from the first 
# so that the user is not recommended a facility the user is already at to keep the 
# list free of duplicates before ranking and returning wait time. The nested 
# subqueries on the latest request cannot be replaced by a join because they 
depend on an aggregate over the whole table. 
"""
# --------------------------------------------------------------------------

queries["filter_facilities"] = f"""
    (SELECT f.facility_name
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

    SELECT f.facility_id, f.facility_name, f.facility_type, f.zip_code
    FROM allocations a
    -- link each allocation to each facility
    
    JOIN facilities f on a.facility_id = f.facility_id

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
    """

# --------------------------------------------------------------------------
#### Get Recommendation List: `LEFT JOIN` + `GROUP BY`
"""
This advanced query returns the list of available facilities, sorted by the 
number of preferences matched [0,1,2] in descending order, breaking ties by 
distance. It selects every facility whose distance is within the preferred 
maximum distance from the heathcare_request currently being allocated 
(earliest according to timestamp), and every facility which meets the 
preferred / required type of care (for now, either the requested specialty 
is in the facility name, or it is a hospital which can provide the requested 
emergency care). LEFT JOIN combines the two, retaining duplicate facilities 
and grouping by facility_name and distance per entry, then sorting by 
COUNT(*) = num_prefs_met 
in descending order and distance. Finally, the facility names with their 
distances are returned.
"""
# --------------------------------------------------------------------------

queries["rec_list"] = f"""

    SELECT tmp1.facility_name, 1+(tmp2.id IS NOT NULL)+(tmp3.id IS NOT NULL) as num_prefs_met, tmp1.d, 
    0 AS est_wait_mins 

    FROM
    (SELECT f.id, f.facility_name, f.facility_type,
        ST_Distance_Sphere(
            POINT(f.longitude, f.latitude),
            POINT(h.longitude, h.latitude)
        ) / 1609.344 AS d
    FROM healthcare_request h, facilities f
    WHERE h.requested_at <= ALL(SELECT h1.requested_at FROM healthcare_request h1)
        AND h.max_distance >= ST_Distance_Sphere(
            POINT(f.longitude, f.latitude),
            POINT(h.longitude, h.latitude)
        ) / 1609.344
    ORDER BY d
    ) as tmp1

    LEFT JOIN

    (SELECT f.id, f.facility_name, f.facility_type
    FROM healthcare_request h, facilities f
    WHERE h.requested_at <= ALL(SELECT h1.requested_at FROM healthcare_request h1) AND (h.required_care LIKE 
    CONCAT('%', f.facility_name, '%')
    OR (h.required_care LIKE '%urgent%' AND f.facility_type = 'Hospital' AND f.emergency_services))
    ) as tmp2 ON tmp1.id = tmp2.id

    LEFT JOIN

    (SELECT f.id, f.facility_name, f.facility_type
    FROM facilities f
    -- from most recent request

    WHERE f.facility_type COLLATE utf8mb4_general_ci IN(
    SELECT h.preferred_facility_type
    FROM healthcare_request h
    WHERE h.requested_at >= ALL (SELECT h1.requested_at FROM healthcare_request h1)
    )

    -- set difference removes everything in second half from the first half

    EXCEPT

    -- facilities user already has in a actice allocation

    SELECT f.id, f.facility_name, f.facility_type
    FROM allocations a
    -- link each allocation to each facility
    
    JOIN facilities f on a.facility_id = f.id

    -- link each allocation back to rest
    -- tells us which user the allocation belongs to
    -- TODO: confirm status value

    JOIN healthcare_request h ON a.request_id = h.request_id
    WHERE a.status = 'active'
    -- only counts allocations that belong to the user who made the most recent request

    AND h.user_id COLLATE utf8mb4_general_ci IN (SELECT h2.user_id
    FROM healthcare_request h2
    WHERE h2.requested_at >= ALL (SELECT h1.requested_at FROM healthcare_request h1))
    -- sorts final result after except

    -- return in order of facility name
    ORDER BY facility_name) as tmp3 ON tmp1.id = tmp3.id

    GROUP BY tmp1.id, tmp1.facility_name, tmp1.facility_type, tmp1.d
    ORDER BY num_prefs_met DESC, tmp1.d;
    """
# --------------------------------------------------------------------------
#### Wait Time Per Recommended Facility: `JOIN` + `GROUP BY`
"""
The below query calculates estimated waiting times for recommended facilities 
based on active visits (assume 15 minutes per visit, for now). The query output 
is sorted by active visits in descending order for demonstration, whereas the 
actual application uses ascending order to prioritize facilities with shorter 
waiting times.
"""
# --------------------------------------------------------------------------


queries["wait_times"] = f"""
    SELECT
        r.id, r.facility_name, r.facility_type, r.facility_subtype,
        r.address, r.latitude, r.longitude, r.d,
        ROUND(r.d, 1) AS distance_miles,
        r.num_prefs_met,
        COUNT(v.visit_id) AS active_visits,
        COUNT(v.visit_id) * 15 AS est_wait_minutes
    FROM (
        {queries["filtered_rec_list"].rstrip().removesuffix(";")}
    ) r
    LEFT JOIN allocations a
        ON a.facility_id = r.id AND a.status = 'active'
    LEFT JOIN visit_log v IGNORE INDEX (allocation_id, idx_visit_alloc_st)
        ON v.allocation_id = a.allocation_id AND v.status = 'active'
    GROUP BY
        r.id, r.facility_name, r.facility_type, r.facility_subtype,
        r.address, r.latitude, r.longitude, r.d, r.num_prefs_met
    ORDER BY active_visits ASC, r.num_prefs_met DESC, r.d;
    """

queries["validate_zip"] = """
    SELECT 1
    FROM ZipCode
    WHERE zip_code = %s
    LIMIT 1;
    """
