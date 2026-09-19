# team072-HealthNav

## Basic Information

|   Info      |        Description        |
| ----------- | ------------------------- |
| TeamID      |        Team-072           |
| TeamName    |        Team072            |
| Captain     |       Maya Bernstein      |
| Captain     |  mbern37@illinois.edu     |
| Member1     |       Irina Malyugina     |
| Member1     |  irinavm2@illinois.edu    |
| Member2     |Vijay Karthick Vaidyanathan|
| Member2     |      vkv4@illinois.edu    |
| Member3     |   Sia Upadhyay            |
| Member3     |      supad81@illinois.edu |

## Project Information

|   Info      |        Description     |
| ----------- | ---------------------- |
|  Title      |       HealthNav        |
| System URL  |      link_to_system    |
| Video Link  |      link_to_video     |

## Project Summary

Our HealthNav app is a web based system to help patients access timely and appropriate medical care that factors in user constraints such as insurance status, facility type, service needs, hospital quality ratings, geographical location and local facility waiting time that impacts care capability. Our application provides a preference driven healthcare routing system that recommends and ranks nearby facilities based on user criteria and facility capacity. 

Users can create a profile via sign up/sign in and can submit healthcare requests by inputting their ZIP code, preferred facility type, required clinical care, distance capacity, and their sorting priorities. Users can also create new requests, autofill requests with default parameters or even reuse saved parameters from their previous requests. 

Upon requesting, the system filters out non matching facilities across data sets that combine HIFLD hospital data, HRSA community Health Center data and CMS datasets that contain hospital quality ratings, performance scores and rank remaining options using a multi factor algorithm. This algorithm evaluates overall hospital ratings and match scores along with the travel distance using Maps API and waiting time estimate from active visit logs of an assumed 15 minute waiting time per patient. Once a user selects their preferred facility the system can generate an allocation entry and active visit log that is equipped with a running timer. 

Users can track their current visit and cancel if necessary and mark it as completed once receiving medical care. Additionally, users can view their previous visits to refer to for future healthcare choices. System administrators have access to backend management controls to add, update, or delete facility records as datasets change.
