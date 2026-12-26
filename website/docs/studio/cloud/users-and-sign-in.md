---
title: "Users and sign-in"
---

# Users and sign-in

Cloud lets people sign in to your app, with nothing to set up with Google, GitHub or an email
service. These are your app's own users. They don't need a Flet Studio account.

## Sign-in methods

Choose them in **Manage › Sign-in**. Your app needs at least one:

- **Email code or link.** A 6-digit code, or a link, sent by email. No password to remember.
- **Email and password**, with a reset by email.
- **Google** and **GitHub**, through Flet's own apps.

Then ask the agent for the screen: "add a sign-in screen with email codes and Google". Only the
methods turned on here work, whatever the app shows.

Sign-in emails come from `noreply@mail.flet.app` with your app's name on them. People stay
signed in for 30 days after they last used the app, and for up to 90 days.

### Where your app runs

The preview, **View app**, and Android, iOS and desktop apps built in Studio work without any
setup. If you host the web build at your own address, add it under **Your web addresses** on
production's **Sign-in** page, with `https`.

## See and manage users

**Manage › Users** lists everyone who signed up, with a search by email. Open a user to:

- make them an **Admin**, or give them roles of your own, such as `editor` or `moderator`;
- **sign them out everywhere**;
- **disable** the account, so they can't sign in;
- **delete** it. What they saved in the app stays.

### Admins and roles

A role does nothing by itself: the app's [rules](database.md#rules-who-can-see-and-change-what)
say what admins may do. Ask for both at once:

```text
Add an admin screen where admins can remove any post. Nobody else can.
```

Users can't change their own roles.

## You are the first user

Turning Cloud on makes you an account in your own app, as its admin, with the email of your
Studio account. Sign in to the published app with that address and you're the admin there too.
You don't count as an active user.

## Preview your app as you, or signed out

The preview's toolbar has a switch for how each run starts:

- **You (admin)**: already signed in as you.
- **Signed out**: to try the sign-in screen, or to be an ordinary user. A test user stays signed
  in from run to run.

On Explorer, the preview uses production, so test sign-ups are real users. Delete them in
**Manage › Users** when you're done.
