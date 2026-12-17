# Setting up Google sign-in (about 10 minutes)

You already have a Google Cloud project named SkillMatch. Google changes the wording of its screens from time to time, so if a name below does not match, look for the closest one.

1. Open https://console.cloud.google.com and make sure the project at the top says **SkillMatch**.
2. Menu, then **APIs & Services**, then **OAuth consent screen** (it may be called **Google Auth Platform**). Choose **External**, set the app name to SkillMatch, add your email as the support email and developer contact, and save. While the app is in "Testing", only the Google accounts you list as test users can sign in. Add your own and your testers' emails there.
3. Menu, then **APIs & Services**, then **Credentials**, then **Create credentials**, then **OAuth client ID**.
4. Application type: **Web application**. Name: SkillMatch web.
5. Under **Authorized JavaScript origins** add `http://localhost:5173` (and later your real website address, for example `https://app.yourdomain.com`). You do not need a redirect URI.
6. Click Create. Copy the **Client ID** (it ends with `.apps.googleusercontent.com`).
7. Put the Client ID in two places:
   - `frontend/.env.local`: `VITE_GOOGLE_CLIENT_ID=<your client id>`
   - the backend environment: `GOOGLE_CLIENT_ID=<your client id>`
8. Restart both. The Google button now appears on the login page.

**Important**
- The Client ID is not secret. The **client secret is not needed** by this app. Never paste it into the project or into a chat.
- The backend refuses a Google token unless it was issued for exactly this Client ID.
- Before real students use the app, change the OAuth consent screen from Testing to In production (Google may ask for a privacy policy link and a short review).
