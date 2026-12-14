<!-- weybig:lesson-topics: lesson content for learners. Business words here are lesson topics, not our business. -->
# Practical labs for students

Choose Technical or Marketing in Learn, Labs or Challenges. Your selection follows you across the three tabs. Each group keeps the same topics in the same order. Start in Learn for a worked example and one question. In Labs, tap a topic to start the exercise directly. Use Challenges for an independent project and draft. Open Competitions for live events.

1. Read the task and tap **Load sample**. This replaces the current input in the editor.
2. Tap **Run lab**. Compare the result with the sample, change one value and run again. Text checks are prompts for self-review.
3. Tap **Save lab inputs** to keep one version on this device. Reopen and run to reproduce the result. Pause saves a checkpoint. Delete removes the lab inputs after confirmation.
4. Return to the brief for the full assignment. Saving a lab does not submit a competition entry.

The phone exercises work offline. The linked providers offer software, learning material, data or limited free access. Some require an account or computer. Confirm current limits before signing up. Inclusion does not imply a partnership.

## Technical

### Agentic AI — Build a cited response

A says water at dawn. B says check soil first. Neither gives a volume. Answer two questions and explain the missing information.

A source is the note that supports your answer. A tells you when to water. B tells you what to check. Neither says how much.

**Sample inputs**

| Field | Value |
|---|---|
| When to water + source | At dawn (A) |
| What to check + source | Check soil (B) |
| How much water? | The notes give no volume. |

Remove the letters A and B. Can a reader still tell which note supports each answer?

Phone only. Use the note search exercise in Free resources.

**Full project**

Answers, citations and a failure case.

1. Open the note-search lab below. Use its three notes as your only sources.
2. Ask what to check before watering and when to log air temperature. Search for a word from each note.
3. Ask how much fertilizer to use. Record that the notes give no answer. Write all three responses below.

Write your own results in the draft box and tap Save practice draft. Open this project again to continue. Enter events separately in Competitions.

- [Hugging Face Agents Course](https://huggingface.co/learn/agents-course/en/unit0/introduction) — Free Agents Course; some hosted models have usage limits. Use mock responses for the core challenge.
- [Microsoft](https://github.com/microsoft/ai-agents-for-beginners) — Free AI Agents for Beginners course; some exercises using hosted models require credentials or paid services.

### Robotics — Drive a virtual robot

Move a robot from the top left to the bottom right of a board with three rows and three columns. The middle square is blocked. Enter one letter per move without spaces.

A simulation lets you practise with an imaginary robot. R moves right, D down, L left and U up. RRDD goes right twice and down twice. Each pair shows column first, then row.

**Sample inputs**

| Field | Value |
|---|---|
| Route | RRDD |

Replace RRDD with RD. The second move hits the centre. Try DDRR to reach the goal along the other edge.

Phone only. Use the route lab twice. Webots is optional for a larger simulation.

**Full project**

Two routes, what happened on each and a rule for avoiding the obstacle.

1. Open the route lab below. Tap Load sample and Run lab. Note the letters and whether the robot reaches the goal.
2. Replace the route with RD and run again. Note which move is blocked. Try another route if you want.
3. Use the back arrow to return here. Write both routes, their results and how the robot can avoid the middle square.

Write your own results in the draft box and tap Save practice draft. Open this project again to continue. Enter events separately in Competitions.

- [Webots](https://cyberbotics.com/) — Webots open-source desktop simulation; a compatible computer is needed.
- [Gazebo](https://gazebosim.org/libs/sim/) — Open-source desktop robotics simulation for more advanced cohorts.

### Automation — Compare alert rules

Enter two different thresholds. The greenhouse should flag 29 and 34 °C only. Compare the two reports.

A threshold is the temperature that switches the alert on. A setting of 30 misses 29. A setting of 29 catches both warm readings.

**Sample inputs**

| Field | Value |
|---|---|
| First threshold | 30 |
| Second threshold | 29 |

Change the second line to 26. Which normal reading triggers an unwanted alert?

Phone only. Use the temperature exercise in Free resources.

**Full project**

A trace for each threshold and one limitation.

1. Open the temperature alert lab below. Keep the four sample readings.
2. Run at 30 °C. Record which warm reading was missed. Change the threshold to 29 °C and run again.
3. Return here and write which threshold worked and why four samples are limited.

Write your own results in the draft box and tap Save practice draft. Open this project again to continue. Enter events separately in Competitions.

- [Node-RED](https://nodered.org/) — Open-source visual workflow editor running locally; hosted services are optional.

### AI-assisted software engineering — Design a regression test

A discount function charges 100 even with a 10% discount. Write a reproducible test and describe the fix.

A 10% discount takes 10 off a price of 100. The expected charge is 90. A test lists what you tried and what should have happened.

**Sample inputs**

| Field | Value |
|---|---|
| Test input | 100 at 10% off |
| Expected charge | 90 |
| Proposed correction | Subtract the discount before returning the total. |

Replace 90 with 100. Read the feedback and explain why that amount is wrong.

Computer, a code editor and a small program you can change.

**Full project**

A minimal patch and test output before and after.

1. In your editor, choose a small function that gives a wrong answer. Keep a copy of its original code.
2. Write one test showing the expected and actual result. Run it before and after changing the function.
3. Paste the test output, a link to the change and any AI assistance below.

Write your own results in the draft box and tap Save practice draft. Open this project again to continue. Enter events separately in Competitions.

- [GitHub Copilot Free](https://docs.github.com/en/copilot/get-started/plans) — Copilot Free for eligible individual accounts, with usage limits; a local editor and tests also work.

### Civilian aviation and drones — Map a virtual field

Two simulated passes cover parts of a 100-cell field. Enter how many cells each pass covers and how many overlap. Aim for at least 90% coverage.

The camera saw 55 squares on one trip and 50 on another. Ten appear twice, so subtract those ten once.

**Sample inputs**

| Field | Value |
|---|---|
| Pass A | 55 |
| Pass B | 50 |
| Shared cells | 10 |

Change the overlap from 10 to 20. More repeated squares means fewer new squares covered.

Computer with PX4 simulation and a grid for recording the routes.

**Full project**

A simulated coverage map and missed-area estimate.

1. On a computer, open PX4 simulation below. Use a virtual field and a simulated camera footprint.
2. Draw two parallel survey patterns over the same field. Mark cells covered by each simulated path.
3. Count uncovered cells and include your map link, assumptions and both estimates below.

Write your own results in the draft box and tap Save practice draft. Open this project again to continue. Enter events separately in Competitions.

- [PX4 simulation](https://docs.px4.io/main/en/simulation/) — Open-source software-in-the-loop simulation; use a desktop and virtual vehicle.

### Space and Earth observation — Measure surface change

Count water cells in two 100-cell satellite samples. Try the example counts, then change one count. Inspect the difference in percentage points.

Each square represents 1% of the same area. A change from 42 to 35 means seven fewer squares contain water.

**Sample inputs**

| Field | Value |
|---|---|
| Earlier water cells | 42 |
| Later water cells | 35 |

Change 35 to 45. A positive difference means the second image has more water.

Internet access and two dated images of the same area in Copernicus Browser.

**Full project**

An annotated map, dates and a cloud-cover note.

1. Open Copernicus Browser below. Search for a familiar lake and choose a clear Sentinel-2 scene.
2. Keep the same bounds and layer. Find another clear date and mark any shoreline change.
3. Save both dates, your annotated map link and a possible cloud or season effect below.

Write your own results in the draft box and tap Save practice draft. Open this project again to continue. Enter events separately in Competitions.

- [Copernicus Browser and data](https://dataspace.copernicus.eu/) — Free access to Sentinel data; registration and service quotas apply for some access methods.
- [NASA](https://software.nasa.gov/software/GSC-19640-1) — GMAT mission-analysis software for a desktop space track.

### Energy — Compare two schedules

Enter a device rating in kW and daily hours before and after a change. Find a schedule that saves energy.

Multiply the heater rating by hours of use. Six hours at 2 kW uses 12 kWh. Four hours uses 8 kWh.

**Sample inputs**

| Field | Value |
|---|---|
| Power in kW | 2 |
| Old hours | 6 |
| New hours | 4 |

Change the last line to 5. How much does running one extra hour cost in energy?

Phone calculator or the energy lab.

**Full project**

A baseline, kWh calculation and sensitivity check.

1. Use the calculator on your phone. Start with a 2 kW heater running 6 hours per day.
2. Multiply power by hours. Repeat for 4 hours and then 5 hours.
3. Write the three totals below and explain how a one-hour change affects the estimate.

Write your own results in the draft box and tap Save practice draft. Open this project again to continue. Enter events separately in Competitions.

- [EnergyPlus](https://github.com/NatLabRockies/EnergyPlus) — Open-source building energy simulation on a desktop.

### Agriculture — Calculate yield

Enter harvested tonnes and hectares for a field. Run again with twice the area and compare yield.

Divide the crop weight by field area. Twelve tonnes on three hectares gives four tonnes per hectare.

**Sample inputs**

| Field | Value |
|---|---|
| Harvest in tonnes | 12 |
| Area in hectares | 3 |

Change the area from 3 to 6. The same crop is now spread over twice as much land.

FAOSTAT data and a spreadsheet that can draw a chart.

**Full project**

A chart, dataset reference and one source of uncertainty.

1. Open FAOSTAT below. Choose one crop, the same year and two places with yield records.
2. Check both values use the same unit. Put the two values into a bar chart in a spreadsheet.
3. Record the chart link, units, source and one factor that makes comparison difficult.

Write your own results in the draft box and tap Save practice draft. Open this project again to continue. Enter events separately in Competitions.

- [FAOSTAT](https://faostat.fao.org/) — FAOSTAT offers free agricultural data; use a downloaded dataset and cite its source.

### Electronics and IoT — Detect a stale sensor

The last update arrived at minute 1. Enter the current minute and maximum allowed age. Try minutes 2 and 4.

The sensor last reported at minute 1. By minute 4 the reading is three minutes old. The limit is two minutes.

**Sample inputs**

| Field | Value |
|---|---|
| Current minute | 4 |
| Maximum age in minutes | 2 |

Change the first line to 2. A one-minute-old reading is still fresh.

Phone notes or paper to sketch the steps.

**Full project**

A schematic or data-flow diagram and timestamped test cases.

1. Use these simulated readings on your phone: 20 °C at 10:00 and 21 °C at 10:01.
2. Draw sensor → timestamp check → display. Mark a reading stale when its age exceeds two minutes.
3. Check the latest reading at 10:02 and 10:04. Write the flow and both results below.

Write your own results in the draft box and tap Save practice draft. Open this project again to continue. Enter events separately in Competitions.

- [KiCad](https://www.kicad.org/) — Open-source electronics design software; schematic work can be completed without buying hardware.
- [Wokwi](https://wokwi.com/pricing) — Browser electronics simulation. Its personal plan has usage conditions; verify commercial classroom or embedded use separately.

### Blockchain — Simulate a transfer

Use fictional tokens. Enter a balance, amount and fee. Check whether the transaction fits the balance. No wallet or real transaction is involved.

Start with ten pretend tokens. Seven go to the recipient and one pays the fee. Two remain.

**Sample inputs**

| Field | Value |
|---|---|
| Balance | 10 |
| Transfer | 7 |
| Fee | 1 |

Change the transfer to 10. The fee makes the total too high. No real money moves.

A public test network explorer. Use only test assets for a live demo.

**Full project**

Network name, public transaction ID and explanation.

1. Choose a test network from the links below. In its explorer find a successful public test transaction.
2. Inspect its status and network. For your own demo, use a test wallet and faucet assets only.
3. Record the public ID and result. Label an inspected example as such. Never include wallet secrets.

Write your own results in the draft box and tap Save practice draft. Open this project again to continue. Enter events separately in Competitions.

- [Ethereum test networks](https://ethereum.org/en/developers/docs/networks/) — Free developer guides and public test networks. Use test ETH only; faucets may impose limits.
- [Solana Foundation](https://solana.com/developers/docs/references/clusters) — Local test validator and devnet development resources; public RPC is rate-limited.
- [XRPL developer community](https://xrpl.org/resources/dev-tools/xrp-faucets) — Test networks and faucet-funded test accounts.
- [Stellar Development Foundation](https://developers.stellar.org/docs/networks) — Testnet and Friendbot for testing with test balances.

### Computer vision — Score a classifier

Of 20 sample images, enter how many were labeled correctly in two runs. Compare accuracy before and after a change.

Accuracy is the share of correct answers. Each of the 20 photos is worth 5%. The sample improves from 14 correct to 17.

**Sample inputs**

| Field | Value |
|---|---|
| Correct before | 14 |
| Correct after | 17 |

Change the second count to 12. Did the change improve the result?

Computer with OpenCV and two images you may use.

**Full project**

Sample images with permission, results and one failure.

1. On a computer, choose two images you may use. Open OpenCV below or use a free notebook.
2. Apply the same edge filter to both images. Compare a clear outline with a difficult one.
3. Include your settings, the image links and one missed or false edge below.

Write your own results in the draft box and tap Save practice draft. Open this project again to continue. Enter events separately in Competitions.

- [OpenCV](https://opencv.org/about/) — Open-source computer vision library; local execution with sample images avoids hosted inference fees.
- [Kaggle](https://www.kaggle.com/code) — Public notebooks and datasets for ML and evaluation. Check dataset licenses and compute quotas separately.

### Defensive security — Write a permission test

A private project has an owner and a visitor. Write one rule for each and a way to verify it with test accounts.

The owner can edit a private draft. A visitor without permission should see nothing. The last line says how you would check.

**Sample inputs**

| Field | Value |
|---|---|
| Owner permissions | Read and edit |
| Visitor permissions | No access |
| Check | Open the same draft in both test accounts. |

Give both people the same access. Read the warning and restore the private setting.

A sample app you own and two test accounts.

**Full project**

A permissions matrix and a documented corrective change.

1. Pick a private draft in a sample app you own. List its author and an unrelated test user.
2. Use the OWASP access-control checklist below. Compare who should read the draft with what your app allows.
3. Record the two permissions, one improvement and how you checked it using test accounts.

Write your own results in the draft box and tap Save practice draft. Open this project again to continue. Enter events separately in Competitions.

- [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/) — Free application security verification standard; use the checklist to review your own project.

### Scientific methods — Compare repeated measurements

Measure the same task twice under the same conditions. Enter the times in seconds to see the mean and spread.

The mean is the average time. The range is the gap between the two times. The sample takes 18 and 22 seconds.

**Sample inputs**

| Field | Value |
|---|---|
| Trial one | 18 |
| Trial two | 22 |

Change 22 to 18. The gap should fall to zero.

Phone notes and the four temperatures in the steps.

**Full project**

A protocol, observations and a repeat-run result.

1. Write a prediction using the greenhouse example: a lower threshold catches more warm readings.
2. Use 22, 26, 29 and 34 °C. Count alerts at or above 30 °C, then at or above 29 °C.
3. Repeat the counts. Write your prediction, both results and whether they repeat.

Write your own results in the draft box and tap Save practice draft. Open this project again to continue. Enter events separately in Competitions.

- [Open Science Framework](https://www.cos.io/products/osf) — OSF supports free research projects and preregistration; check storage limits before uploading datasets.

### Entrepreneurship — Write a discovery note

Use a fictional campus example or an anonymous interview. Separate an observation from your next hypothesis.

The first line names a problem. The second says what a student does today. The last asks what might help.

**Sample inputs**

| Field | Value |
|---|---|
| Problem | Missed events |
| Current workaround | Reads three chats |
| Next question | Would a daily schedule help? |

Replace the last question with “What happened the last time you missed an event?” Compare how much you could learn.

A willing participant and a place to take anonymous notes.

**Full project**

An anonymized problem brief and one assumption to test.

1. Choose a problem such as missing campus events. Ask one person for permission to take anonymous notes.
2. Ask when it last happened, what they did and how much time it cost.
3. Summarize their workaround below without names. Add one assumption to test next.

Write your own results in the draft box and tap Save practice draft. Open this project again to continue. Enter events separately in Competitions.

- [Startup School](https://www.startupschool.org/) — Startup School provides free online startup education; participation carries no funding commitment.

### APIs and product integration — Look up a mock event

Ask a simulated event service for one field. Choose E1 or E2 and enter title or room on the second line. This runs offline.

E1 is Robotics in Room 4. E2 is Design in Studio 2. A successful lookup returns status 200 and the requested value.

| Field | Sample |
|---|---|
| Event ID | E1 |
| Field to display | room |

Change E1 to E9 and run again. A 404 means that event was not found. Try E2 with title to recover.

**Full project**

Phone only. Use the mock event lab and draft box.

A field mapping, three test cases, fallback messages and a limitation.

1. Choose a calendar field such as room. Describe the event ID sent and the response you expect.
2. Run E1 with room and then E9 with room. Copy both status codes and the displayed messages. Try an unsupported field.
3. Write what the calendar should display in each case. Identify one issue the mock cannot test, such as a lost connection.
- [GitHub Copilot Free](https://docs.github.com/en/copilot/get-started/plans)
- [Node-RED](https://nodered.org/)

## Marketing

### Social media — Create a weekly calendar

Plan a campus event. Write one caption per day with a channel and add a metric. Preview the week without publishing.

Each line pairs one platform with a post. The last line names what you will count to tell if the plan worked.

**Sample inputs**

| Field | Value |
|---|---|
| Mon | Instagram: Meet our team |
| Tue | LinkedIn: See the brief |
| Wed | YouTube: Lab demo |
| Thu | Instagram: Ask a mentor |
| Fri | LinkedIn: Meet the judges |
| Sat | Instagram: Join today |
| Sun | YouTube: Watch the recap |
| Success measure | Count registrations |

Replace Monday’s caption with an invitation to register. Does it support your goal?



**Full project**

A 7-day plan with captions, and the number you will check at the end.

1. Open your phone notes and name one college event and its audience.
2. Write seven rows, one per day. Give each a channel, idea and caption.
3. Pick one number to check after seven days.

Save your finished project in your chosen tool. Your lesson checkmark records the question only. No posting is required.

- [Vexel EDI2 (Weybig)](https://weybig.com/edi2) — Weybig's video editor for Windows: cut, captions and 9:16 reels. See the page for the current free offer.
- [HubSpot Academy](https://academy.hubspot.com/) — Free courses on content, social media, email and inbound marketing. Needs a free account.
- [YouTube Creators](https://www.youtube.com/creators/) — Free lessons from YouTube on making, posting and growing videos.
- [LinkedIn Marketing Labs](https://training.marketing.linkedin.com/) — Free LinkedIn courses on posts, pages and ads.

### Content and design — Storyboard a reel

Write three scenes for a 30-second video. Add the matching poster headline.

The three time slots show what viewers see first, in the middle and at the end. The last line becomes your poster title.

**Sample inputs**

| Field | Value |
|---|---|
| 0–5 seconds | Show a robot |
| 5–20 seconds | Demonstrate its route |
| 20–30 seconds | Invite viewers to join |
| Poster headline | Build a robot this weekend |

Change the first scene to show the robot reaching the goal. Read the scenes in order.



**Full project**

A reel script (scene by scene) and a poster draft with one clear message.

1. Open a blank note and choose one message for a college event.
2. Split 30 seconds into a hook, demonstration and invitation. Write what viewers see and hear.
3. Use Canva or a paper sketch to turn the invitation into a poster.

Save your finished project in your chosen tool. Your lesson checkmark records the question only. No posting is required.

- [Vexel EDI2 (Weybig)](https://weybig.com/edi2) — Weybig's video editor for Windows: cut, captions and 9:16 reels. See the page for the current free offer.
- [Canva](https://www.canva.com/) — Free plan for posters, posts and thumbnails. Some templates and elements are paid.
- [YouTube Creators](https://www.youtube.com/creators/) — Free lessons from YouTube on making, posting and growing videos.

### Paid ads — Compare ad performance

Enter impressions and clicks from a sample ad. Change the figures to compare its click rate with a 2% benchmark.

Divide 15 clicks by 500 views and multiply by 100. The result is 3 clicks per 100 views, above the 2% target.

**Sample inputs**

| Field | Value |
|---|---|
| Views | 500 |
| Clicks | 15 |

Change clicks to 5 and run again. Compare 1% with the target.



**Full project**

Three ads, their call to action, and which one you would test first, and why.

1. Open Meta Ad Library below, choose your country and search for one brand.
2. Pick three ads. Copy the action each asks the viewer to take into a note.
3. Choose one ad to test first and explain why. The ad lab below lets you compare sample click rates.

Save your finished project in your chosen tool. Your lesson checkmark records the question only. No posting is required.

- [Meta Ad Library](https://www.facebook.com/ads/library/) — Free. See the ads any page is running on Facebook and Instagram.
- [Google Ads Transparency Center](https://adstransparency.google.com/) — Free. See the ads an advertiser runs on Google and YouTube.
- [Google Skillshop](https://skillshop.withgoogle.com/) — Free Google Ads and Google Analytics courses and certificates. Needs a Google account.
- [Meta Blueprint](https://www.facebook.com/business/learn) — Free courses on Facebook and Instagram marketing and ads.

### SEO (search) — Draft a search result

Pick a phrase someone might search for. Write a title and description and inspect the preview.

The first line is what a student searches for. The title should make it clear the page answers that search.

**Sample inputs**

| Field | Value |
|---|---|
| Search phrase | robotics club |
| Page title | Join the robotics club |
| Description | Build your first virtual robot on Saturday. |

Replace the title with “Welcome”. See whether it still includes the search phrase.



**Full project**

Five phrases with where you found them, plus one title and one description.

1. Open Google Trends below and enter a topic such as college robotics.
2. Check related queries and collect five phrases with their sources.
3. Write a title and a short description using the strongest phrase naturally.

Save your finished project in your chosen tool. Your lesson checkmark records the question only. No posting is required.

- [Google SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) — Google's own free guide to how search works and how to help people find a page.
- [Google Trends](https://trends.google.com/) — Free. Compare what people search for, by place and time.
- [Semrush Academy](https://www.semrush.com/academy/) — Free SEO and content marketing courses. Needs a free account.

### Email and WhatsApp — Prepare a welcome sequence

Draft two unsent invitations. Include a next step and an opt-out in each.

The subject is the email title. The next lines are two messages. Each should explain how to stop receiving updates.

**Sample inputs**

| Field | Value |
|---|---|
| Email subject | You are registered |
| Email body | Check the schedule. Reply STOP to opt out. |
| WhatsApp draft | See the schedule today. Reply STOP to opt out. |

Remove the STOP sentence from one message. Check the wording count. These are unsent drafts.



**Full project**

Both messages, each with one next step and a way to stop receiving them.

1. Open a blank note. Assume a student has just registered for an event.
2. Draft a welcome email with a subject and one action. Rewrite it as a short WhatsApp message.
3. Add an opt-out to both drafts. Keep them unsent.

Save your finished project in your chosen tool. Your lesson checkmark records the question only. No posting is required.

- [Ekko (Weybig)](https://weybig.com/ekko) — Weybig's AI employee for CRM, leads, calls and follow-up email. Leads and CRM stay in Ekko.
- [Mailchimp marketing library](https://mailchimp.com/resources/) — Free guides on email marketing, newsletters and audiences.
- [WhatsApp Business app](https://whatsappbusiness.com/products/business-app/) — Free app for a business profile, quick replies and labels.
- [HubSpot Academy](https://academy.hubspot.com/) — Free courses on content, social media, email and inbound marketing. Needs a free account.

### CRM, leads and follow-up — Build a follow-up sheet

Use fictional names. For each row give an interest, status and next action with a date.

Each line is a different student. List what interests them, what has happened and when to follow up.

**Sample inputs**

| Field | Value |
|---|---|
| Lead A | AI • new • send brief Monday |
| Lead B | Robotics • replied • call Tuesday |
| Lead C | Design • joined • welcome Friday |

Remove Monday from the first line. Check which follow-up now lacks a date.



**Full project**

A sheet with columns, three sample leads and the follow-up plan.

1. Open a spreadsheet. Add columns for alias, interest, status and next contact date.
2. Enter three fictional students and give each a different status.
3. Write the next three follow-up steps with dates.

Save your finished project in your chosen tool. Your lesson checkmark records the question only. No posting is required.

- [Ekko (Weybig)](https://weybig.com/ekko) — Weybig's AI employee for CRM, leads, calls and follow-up email. Leads and CRM stay in Ekko.
- [HubSpot Academy](https://academy.hubspot.com/) — Free courses on content, social media, email and inbound marketing. Needs a free account.
- [Google Forms](https://www.google.com/forms/about/) — Free sign-up and feedback forms. Needs a Google account.

### Analytics — Rank traffic sources

Use sample session counts for three channels. Compare the largest source with total sessions.

A session is one visit. Each line counts visits from one source. The largest count identifies the busiest source.

**Sample inputs**

| Field | Value |
|---|---|
| Search | 120 |
| Social | 80 |
| Referral | 35 |

Change Social to 150. Did it overtake Search?



**Full project**

The three sources with numbers, and one idea you would test because of them.

1. Open the Google Analytics demo account below and choose a GA4 property.
2. Go to Reports → Acquisition → Traffic acquisition. Set last month and sort by sessions.
3. Copy the top three sources and session counts into a note. Propose a test for one source.

Save your finished project in your chosen tool. Your lesson checkmark records the question only. No posting is required.

- [Google Analytics demo account](https://support.google.com/analytics/answer/6367342) — Free. Practise on real website data from Google's demo account.
- [Looker Studio](https://lookerstudio.google.com/) — Free dashboards from spreadsheets and other data. Needs a Google account.
- [Google Skillshop](https://skillshop.withgoogle.com/) — Free Google Ads and Google Analytics courses and certificates. Needs a Google account.

### Landing pages and forms — Prototype a signup form

Draft a headline and two questions. Add a clear button label. Preview the form without collecting data.

The headline tells visitors why to sign up. Two questions collect details. The button describes what happens next.

**Sample inputs**

| Field | Value |
|---|---|
| Headline | Join build day |
| Question one | Which track? |
| Question two | Which session? |
| Button | Reserve my seat |

Change the button to “Submit”. Which version makes the next step clearer?



**Full project**

The form link, the page text and the QR code idea for the poster.

1. Open Google Forms below and create a blank event form.
2. Write up to four questions. Preview the form and check who can access it.
3. Keep the form link and draft a headline and QR placement in your notes.

Save your finished project in your chosen tool. Your lesson checkmark records the question only. No posting is required.

- [Google Forms](https://www.google.com/forms/about/) — Free sign-up and feedback forms. Needs a Google account.
- [Canva](https://www.canva.com/) — Free plan for posters, posts and thumbnails. Some templates and elements are paid.
- [HubSpot Academy](https://academy.hubspot.com/) — Free courses on content, social media, email and inbound marketing. Needs a free account.

### Influencers and referrals — Measure referral success

Enter the number invited and the number who registered. Test what happens if twice as many register.

Twelve people registered from 80 invitations. That is 15 registrations per 100 invitations.

**Sample inputs**

| Field | Value |
|---|---|
| Invitations | 80 |
| Registrations | 12 |

Change 12 to 24. The registration rate should double.



**Full project**

The plan, the message to share and how you will count results.

1. Pick a club and write down who can invite a friend.
2. Draft a short invitation and describe any reward. Use a sample referral code.
3. Explain how you would count unique registrations per code.

Save your finished project in your chosen tool. Your lesson checkmark records the question only. No posting is required.

- [HubSpot Academy](https://academy.hubspot.com/) — Free courses on content, social media, email and inbound marketing. Needs a free account.
- [Meta Blueprint](https://www.facebook.com/business/learn) — Free courses on Facebook and Instagram marketing and ads.
- [YouTube Creators](https://www.youtube.com/creators/) — Free lessons from YouTube on making, posting and growing videos.

### Market research — Compare three offers

Use sample brands or public ads. Note what each promises, then identify a gap.

List who the ads target and three promises. The last line names something all three leave out.

**Sample inputs**

| Field | Value |
|---|---|
| Audience | Students |
| Offer A | Fast setup |
| Offer B | Low cost |
| Offer C | Free trial |
| Gap | No offline access |

Change one offer to include offline access. Does the gap still apply?



**Full project**

Audience, three competitors with what they say in ads, and one gap you found.

1. Search Google Trends below for your product category and choose a region.
2. Find three competing brands in an ad library. Record each promise and its source.
3. Write who the ads target and one need they overlook.

Save your finished project in your chosen tool. Your lesson checkmark records the question only. No posting is required.

- [Google Trends](https://trends.google.com/) — Free. Compare what people search for, by place and time.
- [Meta Ad Library](https://www.facebook.com/ads/library/) — Free. See the ads any page is running on Facebook and Instagram.
- [Google Ads Transparency Center](https://adstransparency.google.com/) — Free. See the ads an advertiser runs on Google and YouTube.
- [Semrush Academy](https://www.semrush.com/academy/) — Free SEO and content marketing courses. Needs a free account.

### Offline and events — Draft a campus poster

Create a text mockup with a location, time and destination for a QR code. Test the link separately before printing.

The first three lines are poster text. The last is the web address a QR code would open. This preview does not generate a code.

**Sample inputs**

| Field | Value |
|---|---|
| Headline | Build day |
| When and where | Saturday, Library hall |
| Call to action | Scan to register |
| QR destination | https://weybig.com/ |

Replace the link with your event page. Check the website name and test the link separately.



**Full project**

The poster draft, the link behind its QR code and the places it will go.

1. Choose an event and a public event link. Open Canva below or sketch on paper.
2. Add the time, venue and call to action. Create a QR code for the link and scan it to verify the destination.
3. List where you have permission to display the poster.

Save your finished project in your chosen tool. Your lesson checkmark records the question only. No posting is required.

- [Vexel EDI2 (Weybig)](https://weybig.com/edi2) — Weybig's video editor for Windows: cut, captions and 9:16 reels. See the page for the current free offer.
- [Canva](https://www.canva.com/) — Free plan for posters, posts and thumbnails. Some templates and elements are paid.
- [Google Forms](https://www.google.com/forms/about/) — Free sign-up and feedback forms. Needs a Google account.

### Go-to-market strategy (GTM) — Test a launch channel

Compare two ways of reaching students. Use sample counts for the same seven days. A first save means one student used the calendar.

12 of 100 students saved an event. That is 12% and two saves above the target. Look at both the rate and the total.

| Field | Sample |
|---|---|
| Channel | Club coordinators |
| Students reached | 100 |
| Students who saved an event | 12 |
| Target saves | 10 |

Replace the four lines with Campus stall, 40, 8 and 10 on separate lines. The rate rises to 20%, but did the stall reach the target?

**Full project**

Phone notes and the launch channel lab. No publishing or ad spend.

Audience, problem, offer, two channel results, seven-day schedule and a decision rule.

1. Day 1. Choose a group, describe the problem in their words and write a one-sentence offer. Pick one action that shows they used it.
2. Days 2–6. Draft an invitation for two channels. Use the lab to compare their expected reach and first saves against one target. Label estimates as simulated.
3. Day 7. Choose the channel most likely to reach your target. Explain what you would change if it missed and what you would measure next.
- [HubSpot Academy](https://academy.hubspot.com/)
- [Google Trends](https://trends.google.com/)
- [Startup School](https://www.startupschool.org/)


### Product-market fit (PMF) — Compare repeat use

Compare two groups over the same time window. Count only people who tried the product and then came back the following week.

A group of people who started together is called a cohort. Divide returning users by starters in each group. A has 60% repeat use and B has 40%, even though B has more returning users.

| Field | Sample |
|---|---|
| Group A starters | 20 |
| Group A returning | 12 |
| Group B starters | 40 |
| Group B returning | 16 |

Change the last line to 28. Which group now has the higher rate? Write one interview question to explore why.

**Full project**

The repeat-use lab and fictional data. Use anonymous notes if anyone volunteers feedback.

Two repeat-use rates, one hypothesis, a limitation, two interview questions and a follow-up experiment.

1. Choose two groups, such as exam candidates and weekly study clubs. Predict which one will return more often and why.
2. Run the lab with sample counts. Record the time window, counts, rates and one possible reason for the difference.
3. Ask what people used before and what would happen if the planner disappeared. Record questions separately from real answers. Choose one improvement to test next.
- [Google Forms](https://www.google.com/forms/about/)
- [Google Analytics demo account](https://support.google.com/analytics/answer/6367342)
- [Startup School](https://www.startupschool.org/)


### Brand positioning and messaging — Build a positioning statement

Turn four short phrases into a message you can read aloud.

The first two lines explain the audience and what they use now. The last two name the product and the benefit. The preview combines all four.

| Field | Sample |
|---|---|
| Audience | Club coordinators |
| Current alternative | five separate chats |
| Product | Club Calendar |
| What people can do | update every member with one edit |

Change the audience to Students and the benefit to see every meeting in one place. Which alternative would students recognise?

**Full project**

Phone notes and the message lab.

Two audiences, two alternatives, two headlines and supporting evidence for each.

1. List what each group uses today and a frustration specific to that group.
2. Run the lab once per group. Rewrite each preview as a headline and a one-sentence explanation.
3. Name a feature or demo that supports each claim. Remove any promise you cannot demonstrate.
- [HubSpot Academy](https://academy.hubspot.com/)
- [Canva](https://www.canva.com/)


### Pricing and packaging — Compare two offers

Estimate the monthly result of a fictional design service. Enter rupees as numbers without symbols. No payment is made.

Ten orders bring in ₹1,000. Delivery costs ₹400 and fixed costs are ₹300. The model leaves ₹300. Five orders cover all costs.

| Field | Sample |
|---|---|
| Price per order | 100 |
| Delivery cost per order | 40 |
| Orders per month | 10 |
| Monthly fixed cost | 300 |

Offer a larger pack for 150 with a delivery cost of 60. Estimate six orders and keep fixed costs at 300. Compare the result with the first offer.

**Full project**

Phone notes and the offer calculator. No real sales.

Two packages, assumptions, monthly results, a lower-demand test and a recommendation.

1. List what each package includes, such as one poster or a poster plus two revisions.
2. Estimate delivery cost, price, monthly orders and fixed costs. Run each offer separately and record the monthly result.
3. Reduce expected orders by half and run again. Explain which offer you would test first and how you would ask customers about price.
- [Startup School](https://www.startupschool.org/)
- [Google Forms](https://www.google.com/forms/about/)
