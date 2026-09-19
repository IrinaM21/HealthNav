# Project Title: HealthNav

## Project Summary

Our HealthNav app is a web based system to help patients access timely and appropriate medical care that factors in user constraints such as insurance status, facility type, service needs, hospital quality ratings, geographical location and local facility waiting time that impacts care capability. Our application provides a preference driven healthcare routing system that recommends and ranks nearby facilities based on user criteria and facility capacity. 

Users can create a profile via sign up/sign in and can submit healthcare requests by inputting their ZIP code, preferred facility type, required clinical care, distance capacity, and their sorting priorities. Users can also create new requests, autofill requests with default parameters or even reuse saved parameters from their previous requests. 

Upon requesting, the system filters out non matching facilities across data sets that combine HIFLD hospital data, HRSA community Health Center data and CMS datasets that contain hospital quality ratings, performance scores and rank remaining options using a multi factor algorithm. This algorithm evaluates overall hospital ratings and match scores along with the travel distance using Maps API and waiting time estimate from active visit logs of an assumed 15 minute waiting time per patient. Once a user selects their preferred facility the system can generate an allocation entry and active visit log that is equipped with a running timer. 

Users can track their current visit and cancel if necessary and mark it as completed once receiving medical care. Additionally, users can view their previous visits to refer to for future healthcare choices. System administrators have access to backend management controls to add, update, or delete facility records as datasets change.

## Creative Components

For the creative component(s) of this project, we are thinking about creating an interactive map using the Python Folium package to mark the different health centers and hospitals recommended. The number of markings that show up in the map are also influenced by a toggle we would like to implement so the user can choose the number of results they would like to see. To add this map visualization, we would like to add an interactive component where users can click on a marking and there will be a pop up with the information of the specific hospital/health center. For example, this would be an example of the popup showing why a specific location was recommended for their preferences and needs, i.e.: 

Why it matched:
- Emergency services
- Within 25 miles
- High CMS rating 

[Here](https://www.geeksforgeeks.org/python/python-adding-markers-to-volcano-locations-using-folium-package/) is an example of the Python Folium Map algorithm taken that will be utilized to understand how to approach this mapping:

```
import folium
import pandas as pd

df=pd.read_csv('Volcanoes.txt')

latmean=df['LAT'].mean()
lonmean=df['LON'].mean()

map5 = folium.Map(location=[latmean,lonmean],
        zoom_start=6,tiles = 'Mapbox bright')
        
def color(elev):
    if elev in range(0,1000):
        col = 'green'
    elif elev in range(1001,1999):
        col = 'blue'
    elif elev in range(2000,2999):
        col = 'orange'
    else:
        col='red'
    return col
    
for lat,lan,name,elev in zip(df['LAT'],df['LON'],df['NAME'],df['ELEV']):
    # Marker() takes location coordinates as a list as an argument
    folium.Marker(location=[lat,lan],popup = name,
                  icon= folium.Icon(color=color(elev),
                  icon_color='yellow',icon = 'cloud')).add_to(map5)
                  
# Save the file created above
print(map5.save('test7.html'))

```

Another component we are planning on adding is a feedback option, so that we can get an idea of users’ opinions and thoughts about the results suggested to them since this application should be personalized towards their health needs and preferences. Through this, we will have a section where users will be asked whether the results are helpful or not. Once the user clicks on the option, for example, if the results are unhelpful, it will direct them to explain their reasoning by clicking on these options: 
- Too far away
- Didn’t meet my needs 
- Facility information wasn’t useful 
- I preferred another facility 
- Other
From this information, we can store the feedback in the database for later analysis and reference to further improve the application towards different users’ needs.

3. We are also devising an original recommendation algorithm for finding the best possible facilities based on the user preferences. This forms an important part of the project. We will also rank them based on the score achieved from the algorithm.

## Usefulness

In the U.S., accessing medical care can be convoluted. To find relevant information on medical center availability, location, and the services offered, individuals must locate and parse multiple, sometimes contradictory sources, with varying levels of detail. This can lead to delays in medical treatment, causing health issues, in addition to wasting valuable time. Moreover, medical centers are frequently understaffed and overwhelmed with patients, leading to long wait times. Patients are unaware of alternative centers that meet their requirements, and thus frequently wait for hours to access critical services. 

Our web application will help lower these barriers, combining previously scattered real-world information about U.S. healthcare centers. Users outsource the decision process to our backend, which uses the user’s stated preferences to recommend the center that will best meet their needs. The recommendations are displayed on an interactive map, where users can click location markers to understand why a location was recommended, and what specific preferences matched. The number of recommendations can also be adjusted by the user, avoiding potential information overload and latency issues caused by returning the whole list, or providing insufficient information. Users are prompted for feedback on recommendations, which we intend to store for possible later analysis. Past recommendations and their user-assigned scores can inform future development of the recommendations algorithm to further improve our application’s usefulness.

Applications covering this domain exist, such as WaitlessER, ER Wait Time, The Patient Wait, Solv, Zocdoc, and HRSA's Find a Health Center, but each lacks one or more critical attributes: (1) detailed location data, (2) information across medical center types (hospital, mobile, etc), (3) functionality reducing the time spent making a decision (i.e. our recommendations feature), (4) assistance with extended wait times, (5) sufficient user input fields to accurately capture their needs and preferences.

## Realness

For our project, we have identified two real-world healthcare datasets that can be utilized together to analyze the availability and geographic distribution of healthcare facilities based on user preference across the U.S. The two sources include the HIFLD 2020 Hospitals dataset and the Health Resources and Services Administration (HRSA) Health Center Service Delivery and Look-Alike Sites dataset with two more additional sources to address specific health conditions and services.

### D.1. HIFLD 2020 Hospitals Dataset

This dataset is provided by the Homeland Infrastructure Foundation-Level Data (HIFLD) on the 543rd Data Site platform, which works to provide GIS data to allow individuals to interact with important issues and information. This specific dataset captures the locations of Hospitals across the 50 U.S. states as well as U.S. territories (i.e. Puerto Rico, Guam, American Samoa, Northern Mariana Islands, Palau, and Virgin Islands). This data was obtained from different state departments. This data can be downloaded as a csv file, which has 7596 rows (i.e. hospitals) with 35 different attributes (e.g. city, state, zip, geographic coordinates, hospital type and status, ownership, total staff, trauma designation, etc.). Thus the order is 35 and the cardinality is 7596. With the latitude and longitude coordinates, we can get the precise location of the hospitals, which would be useful for analyzing the geographic distribution of these hospitals. 
Source: https://543rd-gpc-hub-543rd.hub.arcgis.com/datasets/hifld-2020-hospitals/explore?location=28.503742%2C-15.457895%2C1 

### D.2 HRSA Health Center Service Delivery and Look-Alike Sites Dataset

This dataset includes a list of Health Resources and Services Administration (HRSA)-supported health centers. To provide insight on HRSA, it is a federal agency that helps people who are considered to be uninsured, geographically isolated, and medically vulnerable, which means that they are at a higher risk of facing serious life complications due to their condition. The dataset is provided as a csv and xlsx file, which has 19246 rows (i.e. health centers) with 55 attributes (e.g. health center type, address, city, state, postal code, operating hours per week, etc.). Thus the order is 55, and the cardinality is 19246. This dataset is also regularly updated of the latest healthcare facility information. 
Source:
https://data.hrsa.gov/data/download?titleFilter=Health+Center+Program+Service+Delivery+and+Look%E2%80%93Alike+Sites&
Since the two sources contain more of the locational or geographical location of these services, we think it would be beneficial to include a couple of more datasets to provide further information on the hospitals. 

### D.3 CMS Hospital General Information

This dataset has a list of all hospitals that have participated in Medicare. This dataset has 5419 rows with 38 attributes, including information about hospital location, characteristics, available services, and quality/performance measures that can add to the HIFLD dataset. Thus the order is 5419 and the cardinality is 38. This dataset overall answers the question about the general characteristics and overall quality indicators of the hospitals. 
Source:
https://data.cms.gov/provider-data/dataset/xubh-q36u#overview

### D.4 CMS Timely and Effective Care - Hospital
This dataset provides more detailed information that can be used to join to the previous CMS dataset since they share Facility ID (for the previous dataset, that attribute is its primary key). The dataset has 138,084 rows with 16 columns, which includes hospital-level measures related to different types of healthcare services and clinical performance. Thus the order is 16 and the cardinality is 138084. This dataset answers the question about the specific healthcare measures and performance information available in each hospital. 
Source: 
https://data.cms.gov/provider-data/dataset/yv7e-xc69#data-table 

### D.5 Datasets Working Together
For example, if a user inquires that they would need Emergency Care (service needed), they are insured (insurance status), and want to travel within 25 miles (maximum distance), the application can then use the four datasets together to identify and provide information about facilities that match these preferences.
Since the user is insured, the results do not need to prioritize HRSA health centers. So, the application can consider hospitals as the primary facility option while still allowing health centers to be included based on relevancy to the user’s other preferences. 
First, the HIFLD 2020 Hospitals dataset can be used to identify hospitals within the user’s selected geographic range. The hospital’s latitude and longitude coordinates can be used to calculate its distance from the user, while information such as address, Zip code, hospital type, and trauma designation can provide additional basic characteristics about each hospital. 
Next, with the CMS Hospital General Information dataset, which may be joined based on relevant location information. This can add information on exactly whether the hospital provides emergency services and its overall CMS hospital rating (i.e. Hospital overall rating column), which can allow us to filter or highlight certain hospitals that provide the type of care selected by the user. The CMS Timely and Effective Care dataset can also be utilized to provide additional information about the specific healthcare measures associated with these hospitals if necessary. So, for a hospital with an Emergency Department condition (i.e. Condition) with a measure for Emergency Department Volume (i.e. Measure Name). This can provide additional context about the hospital’s specific service (e.g. emergency department) rather than the overall quality score. 
The HRSA Health Center Service Delivery and Look-Alike Sites dataset can provide information about the health centers as another type of healthcare facility. Although these health centers may be more relevant for users who are uninsured or face barriers to accessing care, they can still be considered based on preferences like facility type, location, and operating hours. 

## Table (Description)

| Table | Description |
|---|---|
| Users | Stores the basic account information of users who access the application. Each user is assigned a unique user ID. |
| User Requests | Stores the requirements provided by a user for a particular healthcare visit. A request may include the preferred facility type, insurance status, maximum travel distance, and other preferences. |
| Health Centers | Stores information about health centers. This includes information such as the facility name, address, geographic coordinates, facility type, and available services. |
| Hospitals | Stores information about hospitals. This includes information such as the hospital name, address, geographic coordinates, hospital type, number of beds, staff, and other available facility characteristics. |
| Visit Logs | Records the visits made by users after selecting a healthcare facility. Each log records when a visit begins and ends and its current status. Active visit logs are used to estimate the current number of users being served at a facility. |
| Allocations | Records the facility selected by the user for a specific healthcare request after the recommendation process. It links each request to the selected health center or hospital and stores details such as the recommendation score and current allocation status. |

## Features (Functionality)

### F.1. Functionality Description

One of the major concerns in the present day is finding healthcare facilities near us that not only fit our needs but also our individual circumstances. A healthcare facility may be geographically close, but factors such as insurance status, preferred facility type, and willingness to travel can significantly affect which option is most suitable. To address this, our application allows users to choose the type of healthcare facility (Health Center or Hospital) they would prefer, insurance status, preferred travel distance, and others. Based on these, the application will rank nearby healthcare facilities and recommend the most suitable option.

The basic functionalities of the application include user sign-up and user sign-in. This will be done by a unique user id, which will help the application track requests, and allocations of that particular user. The user will also be able to see their previous allocations, allowing the user to recollect, and make a decision based on their experience at different facilities.


If a user wants to use the facility, they must create a request. In this the user might give their demands which include the type of facility they prefer, their insurance status, maximum travel distance, among others. The system will first eliminate facilities that do not satisfy the user's basic requirements, such as facility type, required service, insurance compatibility, or maximum travel distance. The remaining facilities will then be ranked based on travel time, estimated waiting time, and other user preferences. Based on this, the application will provide a list of facilities most suitable for the user, so that he can proceed forward.
The requirements of the user might change between two different visits. For the same reason, the application will be designed in such a way that the user could continue with the same details of their previous request, proceed with a default request, or create a new request.

For the healthcare facilities, the application will be taking into account two types of facilities: Health Center or a Hospital.  The dataset for each facility is obtained from independent sources, as given in the previous sections. These will be stored in the backend, and the user will not be able to see all the facilities. Instead, after entering his preferences, he will be given a curated list of facilities based on his requests. The user could then choose the facility he wants to use in the application, creating a corresponding entry in the allocations table, and the visit logs table.

This visit logs table is a key component of our project, allowing us to approximate the current number of people being served at each facility. This active load will be taken into account along with the distance for the next user trying to visit the same facility. We will use an assumed average consultation time of 15 minutes per user to estimate the expected waiting time. If the nearest facility is expected to have a longer wait, the system can consider the next-nearest suitable facility and compare the total estimated travel and waiting time, then present the options to the user. 

Once a user finishes their consultation, they can update their visit status in the application. The corresponding visit log will then be marked as completed. This allows the system to maintain an updated estimate of the number of active visits at each facility.

An administrator will be responsible for maintaining the healthcare-facility information stored in the system. Administrators will be able to add, update, or remove facility records when the underlying datasets are updated or when corrections are required. 

### F.2 Clear Functionality List
| User/Actor | CRUD / Operation | Functionality | Table(s) Involved |
|---|---|---|---|
| User | Create (Insert) | Sign up and create an account | Users |
| User | Read | Sign in and access their account | Users |
| User | Create (Insert) | Create a healthcare request specifying facility type, insurance status, required service, maximum travel distance, and other preferences | User Requests |
| User | Read (Search) | View, reuse, or search previous healthcare requests | User Requests |
| User | Update | Modify an existing healthcare request | User Requests |
| User | Delete | Cancel an existing healthcare request | User Requests |
| User | Read (Search) | Search for suitable healthcare facilities and view their details, rankings, and alternatives | Health Centers, Hospitals |
| User | Create (Insert) | Begin a visit at the selected facility | Visit Logs |
| User | Update | Mark an active visit as completed | Visit Logs |
| User | Read (Search) | View previous visits and facility allocations | Visit Logs, Allocations |
| System | Create (Insert) | Create an allocation when the user selects a recommended facility | Allocations |
| Admin | Create (Insert) | Add a healthcare facility when required | Health Centers, Hospitals |
| Admin | Update | Update healthcare facility information when source data changes or corrections are needed | Health Centers, Hospitals |
| Admin | Delete | Remove an outdated or invalid healthcare facility record | Health Centers, Hospitals |

There is ample scope for advanced database functions such as triggers, and procedures to be included. Some scenarios are discussed below:

| Advanced Database Operation | Functionality | Table(s) Involved |
|---|---|---|
| Stored Procedure | Process a healthcare request and retrieve suitable facilities based on the user's criteria and current facility activity. | User Requests, Health Centers, Hospitals, Visit Logs |
| Trigger | Automatically update the associated allocation when a visit is started or completed | Visit Logs, Allocations |
| Constraints | Enforce valid relationships and data values using primary keys, foreign keys, uniqueness, and other appropriate constraints | All relevant tables |

### (Low-fidelity) UI mockup

Below is a sample mockup of the user request screen and the visit log screen. Standard screens such as sign-up/sign-in and request cancellation follow conventional UI patterns and are omitted from this sample for brevity.

## F.3.1 User Request Screen

This screen lets the user enter ZIP code, preferred facility type, insurance status, required care, max travel distance, and sort priority. Below it, a results panel lists three sample facilities as cards, each showing address, tags, estimated travel/wait/total time, and a match score. Selecting a facility highlights its card and reveals a sticky confirm bar at the bottom with "Cancel" and "Confirm & Start Visit" options. "Reuse Previous Request" auto-fills the form with a saved set of values for quick re-search.

![UI mockup image 1](./mockup1.png "UI Mockup Image")

![UI mockup image 2](./mockup2.png "UI Mockup Image")

## F.3.2 Active Visit (Visit Log)

Shown after confirming a facility, this screen displays a "VISIT ACTIVE" status badge and a summary card with the chosen facility's name, location, and travel/wait/total time estimates. A live running timer tracks visit duration in minutes:seconds. Below that, a simple visit log records status, start time, and facility name. "Cancel Visit" aborts and returns to Screen 1; "End Visitation" completes the visit and also returns to the search screen.

![UI mockup image 3](./mockup3.png "UI Mockup Image")

## Project work distribution
### Backend work distribution: 
We distribute work among members using the key components, each of which covers part of the backend. Team members will also collaborate on subtasks connecting different backend tasks.

### Specific tasks and subtasks (team member responsible)
- Visit log  (Vijay)
    - Using the visit log, find the number of active people in a facility at that point of time.
    - Once a user exits, update the visit log and allocation status to reflect properly to the next user on the active visits at the facility.
    - Work with Maya on the User preferences of the user and the feedback mechanism. 
- Application queries the four datasets appropriately (Sia)
    - Get user input (fixed list of preferences)
    - Union health care information tables
    - Search health care information records for facilities matching the listed preferences
    - Handles missing values correctly
    - Triggers recommendation system
- Recommendation system identifies matching facilities (Irina)
    - User chooses how many recommendations to view
    - Users can provide feedback on recommendations
    - Add to Feedback table for later analysis
    - User inputs the selected facility
- Interactive map (Maya)
    - Folium generates an interactive map of the recommendations
    - User can click facilities to see why there were recommended
- User data logic (Maya)
    - User sign up
    - Takes recommendations + user selection
    - Handles user allocation
    - Triggers visit log logic


