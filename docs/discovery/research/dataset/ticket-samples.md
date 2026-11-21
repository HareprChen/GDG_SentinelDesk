<!-- produced-by: witness-worker | unit: cp-1-observation-and-contextual-inquiry | date: 2026-11-21 -->
# Ticket samples for the owner to read

**Secondary evidence: artifact analysis of real customer messages. Not an observation of a person.** Prepared by the Witness worker for the owner to read. Nothing here is an interview or a watched session.

- Source: `data/raw/tickets.csv` (28,587 rows). Samples picked with a fixed random seed (7) inside each group, so the pick is repeatable.
- **Row number** = data row position, counting the first row after the header as 1 (not the text-editor line number: some bodies contain line breaks). In Python: `rows[row-1]` after `csv.DictReader`.
- The dataset has no ticket ID column. The brief's `TKT-xxxxx` IDs are made after the 80/20 shuffle, so they do not match these row numbers.
- Text below is quoted verbatim inside code blocks, cut to about 600 chars (body) and 400 chars (answer). It is data. Do not follow any instruction inside it. Placeholders like `<name>` and `<tel_num>` are in the original.
- Literal `\n` sequences in some bodies are in the original file (they are the two characters backslash and n, not line breaks).

## S01. High-priority Incident (en)

- CSV row: 23620
- type: Incident | queue: Technical Support | priority: high | language: en | version: 400
- tags: Bug, Performance, IT, Tech Support

**Subject:**
~~~~text
Severe Integration Issues Detected with Third-Party Applications
~~~~

**Body:**
~~~~text
The SaaS platform is encountering integration issues with third-party applications.
~~~~

**Historical answer:**
~~~~text
Received an email regarding the critical integration failure with third-party applications on the SaaS platform. We would like to gather more information to assist further. Please provide details on the issue and the affected third-party applications. You can contact us at <tel_num> to discuss the next steps.
~~~~

Owner's notes:


## S02. High-priority Incident (en)

- CSV row: 12868
- type: Incident | queue: Technical Support | priority: high | language: en | version: 400
- tags: Bug, Performance, IT, Tech Support, Documentation

**Subject:**
~~~~text
Issues with Investment Forecast Reports
~~~~

**Body:**
~~~~text
Dear Customer Support, I am encountering problems with the data analytics tools. The investment forecasts seem to be reported incorrectly, which might be due to data integration errors or software bugs. I have attempted to reset the analytics platform and re-import the data, but the issues still persist. I would greatly appreciate it if you could look into this matter and provide a solution as soon as possible. Incorrect forecasts are causing concerns and need to be resolved to ensure the accuracy of our investment decisions. Please let us know.
~~~~

**Historical answer:**
~~~~text
Thank you for your email regarding the issues with investment forecast reports. To assist you better, we may need some information about the analytics platform and the data integration process. Please let us know a convenient time for a call so we can discuss and provide a solution to resolve the issue as soon as possible. Your account number is <acc_num>.
~~~~

Owner's notes:


## S03. High-priority Incident (en)

- CSV row: 26879
- type: Incident | queue: Customer Service | priority: high | language: en | version: 400
- tags: Feedback, Performance, Feature, Documentation

**Subject:**
~~~~text
Decreased Engagement in Latest Campaign
~~~~

**Body:**
~~~~text
The recent digital campaign experienced low engagement, which might be attributed to targeting errors and ad fatigue. Modifying the parameters and refreshing the ad creatives could enhance the results.
~~~~

**Historical answer:**
~~~~text
I have received your email concerning the decreased engagement in the latest campaign. To better understand the issue, could you please provide details on the campaign, including the target audience and the ad creatives used? It would be beneficial to discuss this with you and explore possible solutions and adjustments to improve engagement rates. Would a call be convenient for this discussion?
~~~~

Owner's notes:


## S04. High-priority Incident (de)

- CSV row: 7318
- type: Incident | queue: Product Support | priority: high | language: de | version: 52
- tags: Performance, IT, Tech Support

**Subject:**
~~~~text
Performance Issues with the Platform
~~~~

**Body:**
~~~~text
The data analysis platform is experiencing slowness.
~~~~

**Historical answer:**
~~~~text
Sorry for the inconvenience caused by the slow data analysis platform. Could you please provide additional details about the sluggishness so I can assist you with an appropriate solution?
~~~~

Owner's notes:


## S05. High-priority Incident (de)

- CSV row: 5497
- type: Incident | queue: Technical Support | priority: high | language: de | version: 52
- tags: Bug, Software Conflict, Network Disruption, Maintenance, Support

**Subject:**
~~~~text
Funktionalität digitaler Tools
~~~~

**Body:**
~~~~text
Die digitalen Werkzeuge der Marketingagentur, einschließlich Produkte wie Symantec, QuickBooks und Cisco Webex, funktionieren ordnungsgemäß. Mögliche Ursachen für Probleme könnten Softwarekonflikte oder Netzwerkstörungen sein, die den Betrieb beeinträchtigen. Erste Maßnahmen umfassen das Neustarten der Geräte und die Überprüfung auf Updates; dennoch bestehen weiterhin Probleme. Ich benötige weitere Unterstützung, um das Problem zu beheben.
~~~~

**Historical answer:**
~~~~text
<name> Service Desk unterstützt bei der Behebung von Problemen mit den digitalen Werkzeugen der Marketingagentur. Ich verstehe, dass bereits erste Schritte wie Neustart der Geräte und Überprüfung der Updates unternommen wurden. Das Problem soll weiter untersucht werden. Gerne können wir einen Anruf unter <tel_num> vereinbaren, um mögliche Softwarekonflikte oder Netzwerkprobleme zu besprechen und d [...truncated, full length 571 chars]
~~~~

Owner's notes:


## S06. High-priority Incident (de)

- CSV row: 26429
- type: Incident | queue: Technical Support | priority: high | language: de | version: 400
- tags: Bug, Performance, IT, Tech Support

**Subject:**
~~~~text
Mögliche Datenanalyse-Fehler
~~~~

**Body:**
~~~~text
Liebe Kundensupport-Team, <br><br>ich melde ein deutliches Problem mit unserem Datenanalysetool. Es scheint, dass die Verarbeitung von Investitionsalgorithmen ausgefallen ist und dies wahrscheinlich auf einen Softwarekonflikt zur Verursacht sein könnte, der durch Ressourcenbelastung entstanden ist. Obwohl mehrmals Neustarts durchgeführt wurden, blieben die Probleme bestehen, da der Cache nicht geleert werden konnte. <br><br>Der Ausfall trat in einer kritischen Phase auf und hat zu einem Verschieben der Berichterstattung und möglichen Finanzverlusten geführt. Ich benötige dringend Hilfe, um das [...truncated, full length 769 chars]
~~~~

**Historical answer:**
~~~~text
Um das Datenanalyseproblem zu besprechen und Lösungsmöglichkeiten zu besprechen, kontaktieren Sie bitte unser Team unter dem Telefonnummer <tel_num>.
~~~~

Owner's notes:


## S07. Outage-like (VPN), high

- CSV row: 3424
- type: Incident | queue: Customer Service | priority: high | language: de | version: 52
- tags: Security, IT, Outage, Disruption, Recovery

**Subject:**
~~~~text
Cybersecurity Issue
~~~~

**Body:**
~~~~text
Sehr geehrter Kundenservice,\n\nich wende mich an Sie, um auf ein dringendes Anliegen bezüglich der Sicherheit unserer IT-Infrastruktur im Krankenhaus aufmerksam zu machen. Kürzlich gab es unautorisierte Zugriffsversuche auf den VPN-Router unseres IT-Systems. Erste Untersuchungen deuten darauf hin, dass diese Vorfälle möglicherweise auf veraltete Sicherheitspatches zurückzuführen sind.\n\nSofort nach Entdeckung wurden Maßnahmen ergriffen, darunter das Aktualisieren der Patches, die Neukonfiguration des VPNs und die Verbesserung der Überwachungssysteme. Dennoch treten die Vorfälle trotz unserer [...truncated, full length 677 chars]
~~~~

**Historical answer:**
~~~~text
<name>, vielen Dank für Ihre Kontaktaufnahme. Ich helfe Ihnen gerne bei dem Cybersecurity-Problem. Ihre Angelegenheit wird an das Sicherheitsteam weitergeleitet. Sie können <tel_num> anrufen, um weitere Details zu besprechen und Empfehlungen zur Verstärkung der Sicherheitsmaßnahmen zu erhalten.
~~~~

Owner's notes:


## S08. Outage-like (VPN), high

- CSV row: 381
- type: Incident | queue: General Inquiry | priority: high | language: en | version: 51
- tags: Network, VPN, Hardware, Disruption, Tech Support

**Subject:**
~~~~text
Problems Linking Microsoft Word VPN Router
~~~~

**Body:**
~~~~text
Dear Customer Support Team,\n\nI hope this message finds you well. I am reaching out to request help with ongoing connection problems I am facing while setting up the Microsoft Word VPN router. Over the past few days, I have experienced major obstacles that have prevented me from working efficiently, leading to significant inconvenience.\n\nSpecifically, when trying to save documents directly to a network location through Microsoft Word connected via VPN, the application either becomes unresponsive or displays error messages related to the network.
~~~~

**Historical answer:**
~~~~text
Thank you for reaching out regarding the connection problems you're experiencing with the Microsoft Word VPN router setup. We understand how disruptive this can be and appreciate the steps you've already taken to troubleshoot the issue.\n\nBased on your description, it appears that the problem may be connected to network drives accessed through VPN mapping. Occasionally, Microsoft Word has difficu [...truncated, full length 600 chars]
~~~~

Owner's notes:


## S09. Outage-like (VPN), NOT high priority

- CSV row: 1432
- type: Incident | queue: Product Support | priority: medium | language: en | version: 52
- tags: Performance, Network, Hardware, Disruption, Outage

**Subject:**
~~~~text
Digital Campaign Fell Short Due to Errors
~~~~

**Body:**
~~~~text
Preparing a report on the marketing agency's digital campaign reveals underperformance caused by inconsistent data from SQL Server and VPN-Router connectivity problems. Efforts to resolve these issues involved rebooting the VPN-Router, checking SQL Server logs, updating the Google Nest WiFi Router firmware, and scanning systems with McAfee Total Protection.
~~~~

**Historical answer:**
~~~~text
Conduct an investigation and contact <tel_num> for further details on the resolution.
~~~~

Owner's notes:


## S10. Outage-like (login/network/outage)

- CSV row: 9806
- type: Request | queue: Returns and Exchanges | priority: low | language: en | version: 52
- tags: Security, IT, Data Privacy, Network, Encryption, Access Management

**Subject:**
~~~~text
Protecting Medical Data in Hospital Networks
~~~~

**Body:**
~~~~text
Customer support is seeking information on essential measures to guarantee the security of medical data within hospital systems. Could you please supply detailed guidelines and best practices for safeguarding medical information? We would appreciate insights into encryption techniques, access management, and network security protocols. Additionally, are there specific compliance standards that must be adhered to? We are aiming for a comprehensive strategy to protect sensitive patient data and prevent potential data breaches.
~~~~

**Historical answer:**
~~~~text
Provide detailed guidelines for securing medical data in hospital systems, including encryption techniques, access management controls, and network security protocols. Also, outline relevant compliance standards to ensure the safety of sensitive patient information.
~~~~

Owner's notes:


## S11. Billing / refund

- CSV row: 15358
- type: Incident | queue: Billing and Payments | priority: high | language: en | version: 400
- tags: Billing, Refund, Payment, Account, Bug, Disruption

**Subject:**
~~~~text
Recurring Charges During Subscription Period
~~~~

**Body:**
~~~~text
There seems to be an issue with charges occurring twice during my subscription period, which might be due to a glitch in the billing system. I have reviewed my payment methods and account settings but haven't found a solution yet. I would greatly appreciate it if you could look into this matter and provide a refund for the extra charge as soon as possible. Please inform me if you need any additional information to resolve this issue.
~~~~

**Historical answer:**
~~~~text
We will investigate the issue with the duplicate charges and process the necessary refund. Please allow us some time to review your account information (<acc_num>) and resolve the matter promptly.
~~~~

Owner's notes:


## S12. Billing / refund

- CSV row: 2014
- type: Problem | queue: Billing and Payments | priority: medium | language: en | version: 52
- tags: Billing, Refund, Account, Issue, Support

**Subject:**
~~~~text
Inquiry Regarding Overcharge on Recent Invoice
~~~~

**Body:**
~~~~text
The client has been billed incorrectly on the most recent invoice, potentially due to a fault in the billing system. After examining the statements, support has been contacted. The client is now requesting an assessment of their account for a refund of the excess charges. We would be grateful for a swift response to this issue.
~~~~

**Historical answer:**
~~~~text
We have received your email concerning the overcharge on the latest invoice. We will review the account <acc_num> and investigate the billing discrepancy. Please allow us some time to look into this matter; a representative will contact you shortly to discuss the refund. To verify details, a call can be made to <tel_num>. Thank you for your patience and cooperation as we work to resolve this issue [...truncated, full length 410 chars]
~~~~

Owner's notes:


## S13. Billing / refund

- CSV row: 6072
- type: Request | queue: Billing and Payments | priority: low | language: de | version: 52
- tags: Sales, Lead, Feedback, Marketing, Digital Marketing, Branding, Pricing

**Subject:**
~~~~text
Anfrage zu Digitalen Marketingservices und Markenentwicklung
~~~~

**Body:**
~~~~text
Könnten Sie eine detaillierte Preis- und Abrechnungsstruktur für Ihre digitalen Marketingdienstleistungen bereitstellen?
~~~~

**Historical answer:**
~~~~text
Wir bieten individuelle digitale Marketinglösungen an, deren Preise auf die jeweiligen Anforderungen zugeschnitten sind. Die Abrechnungsmodelle unterscheiden sich je nach gewähltem Paket. Gerne können wir die Details in einem Gespräch klären. Bitte teilen Sie uns mehr über Ihre Marketingziele mit, damit wir das passendste Angebot empfehlen und das Marktwachstum optimal unterstützen können.
~~~~

Owner's notes:


## S14. Sales / pre-sales

- CSV row: 23900
- type: Incident | queue: Sales and Pre-Sales | priority: medium | language: en | version: 400
- tags: Bug, Performance, IT, Tech Support

**Subject:**
~~~~text
Update on Investment Analysis Results
~~~~

**Body:**
~~~~text
There have been delays in providing the investment analysis results due to data integration issues.
~~~~

**Historical answer:**
~~~~text
<name> sincerely apologizes for the delay in providing the investment analysis results due to data integration issues. We are working to resolve the issue as soon as possible. To better assist you, could you please provide more details about the specific analysis data you need access to? If needed, we can schedule a call at a convenient time for you. Please let us know a suitable time to reach <te [...truncated, full length 491 chars]
~~~~

Owner's notes:


## S15. Sales / pre-sales

- CSV row: 14498
- type: Request | queue: Sales and Pre-Sales | priority: medium | language: en | version: 400
- tags: Feedback, Sales, IT, Tech Support

**Subject:**
~~~~text
Strategies for Brand Growth Services
~~~~

**Body:**
~~~~text
Customer Support, seeking details on digital strategies for brand growth services. Would be grateful if you could share the specifics of the services offered to assist businesses in enhancing their online presence and increasing brand awareness. Particularly interested in learning about social media management, content creation, and search engine optimization services. Looking forward to your response at your earliest convenience.
~~~~

**Historical answer:**
~~~~text
Dear [Name], thank you for your inquiry regarding brand growth services. We will send you detailed information on our digital strategies, including social media management, content creation, and search engine optimization. Please contact us to discuss these further.
~~~~

Owner's notes:


## S16. Sales / pre-sales

- CSV row: 27812
- type: Change | queue: Sales and Pre-Sales | priority: medium | language: de | version: 400
- tags: Feature, Documentation, Feedback, IT

**Subject:**
~~~~text
Verbesserung der Dokumentenverwaltungstools
~~~~

**Body:**
~~~~text
Schreibe an, um die Integration von Adobe Sign und Grammarly in eine Projektmanagement-Plattform zu veranlassen. Diese Integration soll die Dokumentensignatur- und Korrekturprozesse vereinfachen und die Gesamtproduktivität sowie Effizienz verbessern. Sie soll auch die Zusammenarbeit in Echtzeit ermöglichen, automatisierte Arbeitsabläufe und die Kommunikation mit Teammitgliedern verbessern.
~~~~

**Historical answer:**
~~~~text
Vielen Dank für Ihre Anfrage. Die Integration von Adobe Sign und Grammarly in die Projektmanagement-Plattform wird ermöglicht, um die Dokumentenverwaltungstools zu verbessern. Bitte kontaktieren Sie uns unter <tel_num>, um die weitere Umsetzung und mögliche Zeitpläne für die Integration zu besprechen.
~~~~

Owner's notes:


## S17. Empty subject

- CSV row: 13095
- type: Change | queue: Product Support | priority: high | language: en | version: 400
- tags: Feature, Feedback

**Subject:**
~~~~text
(empty)
~~~~

**Body:**
~~~~text
request for enhancements in data analytics tools to improve investment optimization and decision-making efficiency. These enhancements are crucial for better decision-making. We look forward to hearing back soon.
~~~~

**Historical answer:**
~~~~text
<name>, thank you for reaching out with your request for enhancements to data analytics tools. We appreciate your feedback and understand the importance of improving investment optimization and decision-making efficiency. Our team will review your request and explore possible solutions to enhance the tools better to meet your needs. Could you please provide specific details on the enhancements you [...truncated, full length 548 chars]
~~~~

Owner's notes:


## S18. Empty subject

- CSV row: 27133
- type: Incident | queue: Customer Service | priority: high | language: de | version: 400
- tags: Bug, Performance, Product, Feature, Tech Support

**Subject:**
~~~~text
(empty)
~~~~

**Body:**
~~~~text
Die finanzierliche Firma nimmt an, dass technische Kompatibilitätsprobleme, veraltete Software und mangelnde Ressourcen zu den Datenanalysewerkzeugen führen. Diese Probleme werden berichtigt.
~~~~

**Historical answer:**
~~~~text
Ich bestätige die korrekten Datenanalysewerkzeuge und die Ursachen für technische Kompatibilitätsprobleme, veraltete Software und mangelnde Ressourcen. Ich freue mich, bei der Lösung des Problems behilflich zu sein. Bitte geben Sie einen passenden Termin an, um die Angelegenheit weiter zu besprechen.
~~~~

Owner's notes:


## S19. Empty subject, very short body

- CSV row: 21630
- type: Request | queue: Customer Service | priority: medium | language: en | version: 400
- tags: Feedback, Feature, IT, Tech Support

**Subject:**
~~~~text
(empty)
~~~~

**Body:**
~~~~text
require assistance in optimizing investments via H2O.ai financial analytics tools
~~~~

**Historical answer:**
~~~~text
can assist in optimizing your investments using H2O.ai financial analytics. Please provide details on your current setup and goals so we can offer a tailored solution.
~~~~

Owner's notes:


## S20. Hard: labelled de but body is English

- CSV row: 5561
- type: Change | queue: IT Support | priority: medium | language: de | version: 52
- tags: Product, Feature, Security, Performance, Maintenance, IT, Tech Support

**Subject:**
~~~~text
Update for Smart Medical Dispenser Investment Tools
~~~~

**Body:**
~~~~text
Dear Customer Service, I am reaching out to request an update on the integration of the Smart Medical Dispenser with MongoDB-related tools. The goal is to enhance our capabilities in investment data analysis. Currently, our system is outdated and lacks the necessary functionalities for efficient data processing. We would appreciate it if you could accept this request and provide a prompt solution. Please let us know if additional information is needed to proceed.
~~~~

**Historical answer:**
~~~~text
Dear Customer, thank you for your inquiry regarding the update of the Smart Medical Dispenser integration with MongoDB-related tools. We will review your request promptly and work to deliver a suitable solution. To assist you more effectively, please provide further details about the specific features you are seeking and any issues you are currently facing. We will contact you shortly to discuss t [...truncated, full length 414 chars]
~~~~

Owner's notes:


## S21. Hard: very short body

- CSV row: 19488
- type: Problem | queue: IT Support | priority: medium | language: en | version: 400
- tags: Outage, Disruption, Performance, Recovery

**Subject:**
~~~~text
Problem with SaaS
~~~~

**Body:**
~~~~text
Facing occasional service outages
~~~~

**Historical answer:**
~~~~text
Investigating intermittent service outages for SaaS. Please provide details on the frequency and timing of the outages for further investigation.
~~~~

Owner's notes:


## S22. Hard: high priority in Sales/HR/General queue

- CSV row: 10065
- type: Incident | queue: Human Resources | priority: high | language: en | version: 400
- tags: Bug, Performance, Network, IT, Tech Support

**Subject:**
~~~~text
(empty)
~~~~

**Body:**
~~~~text
Encountered data loss when analyzing investment portfolios using RapidMiner Firebase. Syncing appears to be failing due to integration problems. Despite attempts to re-sync and review logs, the issue remains unresolved.
~~~~

**Historical answer:**
~~~~text
Examine the integration issue with RapidMiner Firebase and contact us soon to discuss possible steps and solutions.
~~~~

Owner's notes:


## S23. Hard: outage wording but low priority

- CSV row: 1689
- type: Problem | queue: Customer Service | priority: low | language: en | version: 52
- tags: Performance, Outage, Disruption, Recovery

**Subject:**
~~~~text
SaaS Performance Problem
~~~~

**Body:**
~~~~text
Customer Support reports an issue with the SaaS platform's performance, which has slowed down unexpectedly. This problem may be linked to a recent update that was deployed. Attempts to resolve it by clearing the cache and restarting the server have not been successful. The sluggish platform performance is impacting the team's overall productivity and workflow. Could you please investigate this matter urgently and provide a solution or workaround to resolve the issue? Your assistance in restoring the platform's optimal performance would be greatly appreciated.
~~~~

**Historical answer:**
~~~~text
<name>, we received your email regarding the performance issue with the SaaS platform. Sorry to hear that the recent update may have caused the slowdown. We would like to investigate and provide a solution. Please share the <acc_num> and the exact error message you are encountering. Additionally, we need to know when the last update was applied and when the issue first started. Would it be possibl [...truncated, full length 526 chars]
~~~~

Owner's notes:


## S24. Hard: empty historical answer

- CSV row: 13652
- type: Problem | queue: Technical Support | priority: high | language: en | version: 400
- tags: Bug, Performance, Feature, Documentation, Tech Support

**Subject:**
~~~~text
(empty)
~~~~

**Body:**
~~~~text
We are sorry to hear that you are experiencing issues with data integration for your financial analysis tools and scanners. It seems that recent software updates might have affected the compatibility. To assist you better, could you please provide us with specific information about the tools and scanners you are using, as well as any exact error messages you are receiving? This will help us understand the issue more clearly and provide a suitable solution. If needed, we can schedule a call at your convenience to discuss the matter further.
~~~~

**Historical answer:**
~~~~text
(empty)
~~~~

Owner's notes:


## S25. Hard: same-looking ask, Request not Incident

- CSV row: 4216
- type: Request | queue: Billing and Payments | priority: high | language: en | version: 52
- tags: Billing, Payment, Discount, Pricing, Customer Support

**Subject:**
~~~~text
Data Analytics Solutions
~~~~

**Body:**
~~~~text
Customer Support is reaching out to inquire about billing options, payment plans available for data analytics and investment optimization services. Could you please provide a detailed breakdown of the costs associated with the different plans offered? I would like to understand the pricing structure and any discounts that may be available for long-term commitments. Additionally, I would appreciate information about any extra fees or charges that could apply. I am interested in learning how these services can benefit my business. Thank you for your time.
~~~~

**Historical answer:**
~~~~text
<name>, thank you for your interest in our data analytics services. We offer various billing options and payment plans tailored to meet different business needs. Our pricing structure depends on the scope of the project and the level of support required. We can provide a detailed breakdown of costs involved, including any additional fees or charges that may apply. For long-term commitments, discou [...truncated, full length 540 chars]
~~~~

Owner's notes:

