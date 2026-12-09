# Example rules for the daily outreach

This is an example. Copy it to `$WEEKLY_SOCIAL_HOME/brands/<your-brand>/outreach-rules.md` (or wherever `rules_file` points in your `outreach.json`) and change it for your business. The examples use an invented cafe, "Corner Cafe", and an invented person, John Smith.

Two moments of the day use these rules: the daily review, which looks for people to write to and drafts the messages, and the daily outreach (`daily-outreach`), which checks the drafts against these rules before showing them to you.

## 1. Whom to write to

Write to someone only if all four things hold:

1. **They fit your ideal customer.** What you saw on their profile or page matches the customer you described for your brand (field, size, place). If you doubt it, they do not go in.
   - Example: Corner Cafe sells specialty coffee beans to small neighborhood cafes. A neighborhood bar that shows its counter and its espresso machine fits. A chain with 40 locations and its own supplier does not.
2. **They are active.** They posted in the last few weeks. An account with no posts for months will not read the message.
3. **They have the minimum audience, if you write to individuals.** If it is a person or a creator, they have at least `min_followers` followers (in your `outreach.json`). If the number is not visible in what you read, note it as `followers: to verify` and `daily-outreach` checks it before sending. Businesses are not held to a minimum.
4. **You know where they are**, if your business depends on place. A city, a province, a phone number with the country code or a website with the country domain. If it is not known, they do not go in.

Also:

- **Never twice to the same person.** If they appear in `sent.csv` as `sent`, or in `seen.csv` as `sent` or `skipped`, they are not written to again. If they appear in `seen.csv` as `proposed` (proposed but not sent, for example because the run was cut short), they can be proposed again. Which columns `seen.csv` has and what each status means is defined in one place only: the `weekly-social` skill, file `references/daily-review.md`, section Output. Replies to someone who wrote to you do not count as a second message.
- **Never to your competition** or to accounts tied to it.
- **Few and good.** If on one day 4 fit, it is 4. The number is not filled up with doubtful profiles.

## 2. What proof is needed

- A page you opened that shows the business or the person: their website, their public profile, a press article, a public listing. The summary a search engine writes is not proof; the title and link of the result do help you find the page, but you have to open it.
- If the message mentions something that changes (how the business works, a novelty, a tool it uses), the source has to be recent: up to 3 months for technology topics, up to 6 months for everything else. If it has no visible date, treat it as old.
- Never guess a job title, a name or a fact. If you did not read it, it does not go in.
- Never store anyone's personal phone number or email.

## 3. What a good first message has

1. **It is written for that person, from start to end.** The same text sent 10 times a day looks like spam and the network may stop it. Two messages on the same day share no sentence.
2. **It opens with a real detail** from their page or their work, in one or two short sentences. A fact, not a compliment.
   - Good: "Hi John! I saw you open early on Saturdays and bake butter croissants."
   - Bad: "Hi! I love your account, your content is amazing."
3. **It says what you do and why it helps that person**, in two to four sentences, in your own words. Only facts about your brand that are approved and that you can re-read today at the source (your website, your price list).
   - Example: "We roast specialty coffee in the neighborhood and bring it to small cafes every week. If you like, I can drop off a trial bag so you can try it at your counter."
4. **One single form of address** in the whole message: informal for a person, plural or formal for a business with a team, as your language and your voice use it.
5. **It ends with something easy to answer** or with a single link to your website. No more than one link.
6. **It is short.** It should be readable on a phone screen without tapping "see more". As a reference, under 600 characters.
7. **It sounds like a person.** In your brand's voice (`voice.md`), no brochure language, and no emojis if your voice does not use them.

## 4. What is never done

- Inventing anything: a mutual contact, a conversation that did not happen, a fact you did not read, a customer, a figure.
- Speaking badly of another company or of the tool the person uses.
- Putting a price or a promotion you did not re-read today at the source.
- Insisting: someone who did not answer does not get a second message unless you decide so. Someone who said no, never again.
- Sending the same text to several people.
- Writing to accounts that look like they belong to minors.
- Using bought lists or data the person did not make public.

## 5. Example of a rule specific to one business

Each business adds its own. For example, if what you offer replaces a tool the person already uses, look at the link in their bio before sending:

- If they use the tool you replace, it is sent as is.
- If they use another, similar one, it is sent, but the text cannot name the tool they no longer have: that sentence is changed and shown to you before sending.
- If they have their own website or no link at all, it is not sent: it is held, with the reason.

## 6. How each proposal has to arrive from the daily review

`daily-outreach` reads `$WEEKLY_SOCIAL_HOME/outreach/reports/YYYY-MM-DD.md`. Each proposal, numbered:

````markdown
### 1. Plaza Cafe (example-brand, Instagram, first message)
Profile: https://www.instagram.com/plazacafe.example/
Why: neighborhood cafe, posts every day, shows its counter. Source: <link to the page you opened> (<date>)
Followers: 2,300 (seen on the profile) | to-verify
Message:
```
<full text, exactly as it would go out>
```
````

For a reply to a received message, "Profile" is replaced by the link to the conversation, and "first message" becomes "reply".
