# Stage 4.2 - Advanced Database Features

## Stored Procedure
- Validates Zip Code, makes the request, generates recommendations
- Runs in GCP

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
