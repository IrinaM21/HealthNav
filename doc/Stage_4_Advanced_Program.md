# Stage 4.2 - Advanced Database Features

## Stored Procedure
- Validates Zip Code, makes the request, generates recommendations
- Runs in GCP

CREATE PROCEDURE sp_request_and_recommend( 
  IN p_request_id INT, 
  IN p_user_id INT, 
  IN p_max_distance DECIMAL(5,2), 
  IN p_zip_code CHAR(5), 
  IN p_facility_type VARCHAR(30), 
  IN p_insurance VARCHAR(20), 
  IN p_required_care VARCHAR(100), 
  IN p_latitude DECIMAL(9,6), 
  IN p_longitude DECIMAL(9,6), 
  IN p_requested_at DECIMAL(16,6) ) 

BEGIN

  IF NOT EXISTS (SELECT 1 FROM ZipCode WHERE zip_code = p_zip_code)

  THEN 
    SELECT "zipcode not found" AS message; 
  ELSE -- save the new healthcare request 
    INSERT INTO healthcare_request (request_id, user_id, max_distance, requested_at,zip_code,     preferred_facility_type, insurance_status, required_care, latitude, longitude) VALUES (p_request_id,p_user_id, p_max_distance, p_requested_at, p_zip_code, p_facility_type, p_insurance, p_required_care, p_latitude, p_longitude); 

    -- advanced query 1 
    SELECT tmp1.id, tmp1.facility_name, tmp1.facility_type, tmp1.facility_subtype, tmp1.address, tmp1.d,
tmp1.latitude, tmp1.longitude, 1+(tmp2.id IS NOT NULL)+(tmp3.id IS NOT NULL) as num_prefs_met, COUNT(v.visit_id) AS active_visits, COUNT(v.visit_id) * 15 AS est_wait_minutes

    FROM 
    -- facilities within our max distance 

    (SELECT f.id, f.facility_name, f.facility_type, f.facility_subtype, f.address, f.latitude, f.longitude,
          ST_Distance_Sphere(
              POINT(f.longitude, f.latitude),
              POINT(h.longitude, h.latitude)
          ) / 1609.344 AS d
    FROM healthcare_request h, facilities f
    WHERE h.request_id = p_request_id
          AND h.max_distance >= ST_Distance_Sphere(
              POINT(f.longitude, f.latitude),
              POINT(h.longitude, h.latitude)
          ) / 1609.344
    ORDER BY d
    ) as tmp1

    LEFT JOIN 
    -- facilities matching the required care 
    (SELECT f.id 
    FROM healthcare_request h, facilities f 
    WHERE h.request_id = p_request_id 
    AND (h.required_care LIKE CONCAT('%', f.facility_name,'%') 
    OR (h.required_care LIKE '%urgent%' AND f.facility_type = 'Hospital' AND f.emergency_services)) 
    ) AS tmp2 ON tmp1.id = tmp2.id 
    LEFT JOIN 
    -- advanced query 2 
    (SELECT f.id FROM facilities f 
    WHERE f.facility_type COLLATE utf8mb4_general_ci IN (SELECT h.preferred_facility_type FROM healthcare_request h WHERE h.request_id = p_request_id) 
    EXCEPT 
    SELECT a.facility_id 
    FROM allocations a 
    JOIN healthcare_request h ON a.request_id = h.request_id 
    WHERE a.status = 'active' AND h.user_id = p_user_id ) AS tmp3 ON tmp1.id = tmp3.id 
    LEFT JOIN allocations a ON a.facility_id = tmp1.id
    LEFT JOIN visit_log v ON v.allocation_id = a.allocation_id AND v.status = 'active'
    GROUP BY tmp1.id, tmp1.facility_name, tmp1.facility_type, tmp1.facility_subtype, tmp1.address, tmp1.d, tmp1.latitude, tmp1.longitude
    ORDER BY num_prefs_met DESC, tmp1.d 
    LIMIT 50; 
  END IF; 
END

## Trigger
- Updates allocations after visit log
- Runs in GCP
```
CREATE TRIGGER AllocateTrig
	AFTER UPDATE ON visit_log
	FOR EACH ROW
	BEGIN
		IF (NEW.status <> OLD.status) AND ((NEW.status = 'completed' OR NEW.status = 'cancelled')) THEN
			UPDATE allocations
			SET status = 'completed'
			WHERE allocation_id = NEW.allocation_id;
	END IF;
END;
```

## Transaction

- Used for safe concurrent booking, checks active visits + est wait time
- In [the app sources](./frontend/queries.py): (queries["safe_booking"])

```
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
```
