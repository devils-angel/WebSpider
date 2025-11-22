WebSpider is the Python-based API/scraping mini project executed to extract information that goes to the FSMA STORI website, retrieves issuers, and for each issuer downloads their Annual Financial Reports (in English or Dutch) from 2011 onward. For each issuer, extract the LEI from STORI and save each report using the naming format:
IssuerName_LEI_AnnualReport_PublicationDate.pdf.
Runs this process for 5 reports as a demonstration, not for all issuers

## PLAN OF ACTION

Open the page

Select each issuer from the dropdown

Select each year (2011 → today)

Wait for results to load

Extract the financial-report URLs

Repeat for all issuers