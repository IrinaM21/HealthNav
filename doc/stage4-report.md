# Project Reflection Report

## 1. Please list out changes in the directions of your project if the final project is different from your original proposal (based on your stage 1 proposal submission).

The core functionality of HealthNav remained consistent with our Stage 1 proposal: users can create an account or sign in, submit a healthcare request using the same inputs. Then they receive a ranked list of nearby hospitals and community health centers along with estimated wait times based on live active visits. Once a user selects a facility, the system creates an allocation and starts an active visit log with a manually refreshed timer, allowing the user to track, cancel, or complete their visit and submit post-visit feedback. A few technical directions changed during implementation, which we will discuss later in this report.

## 2. Discuss what you think your application achieved or failed to achieve regarding its usefulness.

When it comes to identifying whether our application has achieved its usefulness detailed in our original proposal, we look to see if it has ultimately accomplished the functionalities we desired for it to encompass for patients in the U.S. We can say with certainty that our application has the recommendation and search features available for patients to conduct effective research all in one location. They can input their preferences in what they are looking for and our system will output the nearest facilities that may meet some or most of their needs. However, with these accomplishments, we do recognize that there are some areas that our application may have failed. This includes providing users the option to determine the facilities that accept their specific insurance plan. We realize that this is an important detail that is a regular challenge for individuals when searching for the right healthcare facility for them. If we were to achieve this feat, this application would more accurately recommend users to facilities that they can truly afford. 

## 3. Discuss if you changed the schema or source of the data for your application.

Our schema did not change much. We still use the same four real-world healthcare datasets—HIFLD 2020 Hospitals, HRSA Health Center Service Delivery and Look-Alike Sites, CMS Hospital General Information, and CMS Timely and Effective Care, along with populated U.S. ZIP code data in ZipCode. The database consists of the same 7 core tables originally planned. However, as discussed in the following question, we needed to join additional tables for the Hospital data. Additionally, we added a surrogate facilities.id primary key, on finding Hospital and Health Center data each have their own, overlapping facility_id attributes.

## 4. Discuss what you change to your ER diagram and/or your table implementations. What are some differences between the original design and the final design? Why? What do you think is a more suitable design? 

In our original ER diagram and table implementation, we had the Hospital and HealthCenter tables, which contains specific hospitals and healthcare centers from the datasets we are utilizing for our application. The thing that we did not recognize to consider is how there are three tables involved in the creation of the hospitals table (i.e. HIFLD 2020 Hospitals, CMS Hospital General Information, and CMS Timely and Effective Care). So, in order to join these datasets, we would have to create their individual tables and identify the primary and foreign keys that would allow us to join them together. Our table implementation is in essence different from what we originally displayed near the beginning of the project. We think our final design is the more suitable one, with a parent facilities table, which has a surrogate id key to handle the overlapping (Hospitals, Health Centers) facility_ids, and lets allocations reference any facility type.

## 5. Discuss what functionalities you added or removed. Why?

The form in our application still collects the insurance status but doesn’t change the results. Our data covers only two facility types, hospitals and health centers, so we couldn’t tie insurance coverage to individual facilities. Other attributes (i.e. preferred facility type) now replace the functionality the insurance type was meant to serve by allowing users to manually choose whether they prefer hospitals or health centers based on their individual circumstances and care needs. 
We removed modifying and cancelling saved user requests. Our final application creates a new request each time which allows us to keep a clean record for all allocations and visits. 
Finally we had initially cut viewing previous visits and allocations from the application so we could focus on the core request and visit flow. Once we did have the flow working, we revised the original idea to instead be a visit history page so users can refer to past visits when choosing facilities. 

## 6. Explain how you think your advanced database programs complement your application.

Our trigger complements our application by keeping the visit_log and allocations consistent. When a visit is completed, Allocations are updated accordingly.
The stored procedure allows users to make a healthcare request safely, validating the zip code (checks if it’s in the table) and generates the recommendation list, with a wait time column.
Finally, the transaction enforces booking rules (1 active visit per user, no overbooked facilities) while managing concurrent allocations and visit log updates. This allows HealthNav to assist multiple users at a time effectively.

## 7. Each team member should describe one technical challenge that the team encountered.  This should be sufficiently detailed such that another future team could use this as helpful advice if they were to start a similar project or where to maintain your project. 

### Maya

The selection of the dataset(s) is what ultimately jumpstarts the transformation of a forming idea into the final product that becomes a tangible solution to the problem we want to address throughout this semester. To explain further, when choosing the three hospitals dataset, there are different identifiers involved (e.g. hospital name and facility id) that we would have to determine how to join together in order to construct a hospitals table with relevant information for our application. In other words, we first had to determine which columns or variables to use when joining the tables of datasets from different sources, as these decisions would directly influence the accuracy of the final construction of these tables. For example, when I was joining these three hospital datasets, I noticed that the facility_subtype column contained incorrect values, suggesting that the tables were not being matched correctly. This demonstrated how an incorrect joining approach could introduce some inconsistencies into a combined table. This is a technical challenge that we did not expect to occur, but has arisen due to not only working with more than one dataset, but also ones that are from different sources.

### Irina

When possible, read the requirements carefully and ahead, before system design. Another technical challenge we had was refactoring the code to meet the Stage 4.2 requirements. After completing the Stage 4.1 frontend and CRUD operation, we wrote TODOS listing queries to complete our application, and completed them before starting Stage 4.2. This led to significant refactoring to accommodate our advanced programs, particularly the procedure and transaction. Reading the Stage 4.2 requirements first would save time, because we would complete the required backend work in one pass.

### Sia

A few technical challenges appeared when we implemented our keyword search feature (visit history page). For example, the start and end timestamps for a visit are stored in the visit_log table in unix epoch seconds, and were then converted using MySQL's FROM_UNIXTIME(), but are displayed in the local time zone (CST) in the visit history st.dataframe. We noticed this when testing keyword search by timestamp. One error that appeared: searching by date did not return the expected records. We fixed this by setting each database connection's offset to the app's, and used the built-in MySQL DATE_FORMAT() function, ensuring that the search matches the displayed format. In such cases, running tests throughout the development process was very helpful in building our app efficiently. Similarly, we also ran into conversion issues when comparing columns due to an illegal mix of collations despite the same character set. We fixed it by adding COLLATE utf8mb4_general_ci to the comparison so both columns can follow the same rules and resolve the conflict. 

### Vijay

A technical challenge we ran into was deploying our Streamlit frontend on Google Cloud Run without using Dockerfiles while connecting securely to our Cloud SQL MySQL database. During deployment, Cloud Run Buildpacks initially failed because the app needed an explicit entrypoint, and public access was blocked by an IAM policy warning. We resolved the build failure by adding a Procfile to start Streamlit on Cloud Run's $PORT, and future teams should keep Procfile in frontend/ and configure --add-cloudsql-instances with roles/run.invoker permissions when redeploying.

## 8. Are there other things that changed comparing the final application with the original proposal?

We altered the creative component of our application from our original ideas in our proposal. The proposed Python folium map was replaced with streamlit’s built in st.map. It shows the recommended facilities and updates with a result count slider. We also changed our feedback feature to allow users to add an optional comment after a visit and leave a 1-5 rating based on their experience. Originally in our proposal we had planned to implement preset reason buttons but felt they constrained the user on their unique experience and opinion. 
Otherwise the application is consistent with the proposal. It still includes user sign up and sign in, healthcare requests with preferences like facility type, required care, and maximum distance, ranked facility recommendations, allocations when a user selects a facility, and active visit tracking with a visit timer and wait time estimates.  

## 9. Describe future work that you think, other than the interface, that the application can improve on

We would like to integrate insurance data. Currently, healthcare request inputs include insurance status, but is functionally replaced by the use of “preferred facility type” and "required care" in generating the recommendation list. Additionally, status is either “Active” or “Inactive,” as opposed to a specific plan. Finding facilities and providers compatible with one’s insurance is a major challenge in accessing healthcare in the U.S., where our intended users are. We believe assisting with this, in addition to locating facilities and booking them, would significantly improve HealthNav’s utility to users.
HealthNav could also benefit from an improved user experience (UX). For example, the latitude and longitude are currently input manually by the user. This requires the user to open a separate tab, and search the latitude and longitude corresponding to their current physical address. One future improvement we’re considering is automatically filling this information using streamlit-geolocation, or a similar component or Python package, which reads the user’s browser location using the HTML5 Geolocation API. Since our goal is to help users save time on traditionally time-consuming and stressful healthcare-related tasks, expediting the process of creating requests would benefit our application’s usefulness.
We could also make the UX smoother by updating our transaction to permit overrides for the wait-time block. The current implementation may be too rigid. Rigidity can compromise the UX. In this case: some users may be willing to wait for an hour, especially if there are no care options with a lower wait time within a reasonable distance. HealthNav already handles the rigidity issue by allowing some flexibility on preferences, allowing users to choose from options across a range of preferences met. We believe our application would benefit from an even better UX allowing users to decide on the wait time as well.
Finally, our estimated wait times for each facility are calculated by simply multiplying the number of currently active visits by 15 minutes. This may be much higher, or much lower than the true wait time, depending on the facility and type of care offered. Estimated wait time is a key part of HealthNav’s usefulness, helping users avoid wasting time waiting for an appointment at an overbooked facility. Based on this, we believe that more precise wait time estimates would improve our application. One approach we are considering is using Machine Learning (ML) to predict the wait time (i.e. using multiple linear regression, perhaps using keywords or embeddings for text attributes such as facility names).

## 10. Describe the final division of labor and how well you managed teamwork.

We managed teamwork reasonably well. For Stages 1 and 2, we organized work, discussed the best approach, and completed the assignments in 1-2 in-person meetings. After, we decided to work more efficiently, meeting in person or only to agree on the approach, tasks, and timeline. For Stages 3 and 4, we split tasks evenly among (4) group members, and completed independent work before meeting again to integrate our work and submit. For all stages, we communicated online, making sure the whole group is clear on the current plan and progress.

### Division of labor:

#### Maya:
- Advanced Program: Trigger
- Advanced Query: Combine Hospital Info
- CREATE tables: facilities, hospitals, healthcare centers
- Additional Queries: insert_visit, complete_visit, delete_visit
- Find + insert facility data
- Project Video Editing

#### Sia:
- Advanced Program: Stored Procedure
- Advanced Query: (Initial) Filter Facilities
- Merge Advanced Queries (Filter Facilities, Rec List, Wait Time per Facility) into Procedure
- CREATE tables: users, healthcare request
- App: streamlit frontend
- Additional Queries: next_id, insert_request, request_by_id

#### Irina:
- Advanced Program: Transaction
- Advanced Query: (Initial) Rec List
- Merged / filtered recommendation list
- CREATE tables: feedback, allocations
- Additional Queries: insert_allocation, insert_feedback
- App: streamlit frontend, keyword search
- GCP hosting

#### Vijay:
- Advanced Program: Constraints (visit log, zip code)
- Advanced Query: (Initial) Wait Time per Facility
- CREATE tables: visit log, zip code
- INSERTing, joining zip code, user data
- Additional Queries: user_active_visit
- GCP hosting