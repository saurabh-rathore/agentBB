# Bitbucket Repository Migration Agent

This agent automates the migration of Bitbucket repositories from one or more source workspaces to one or more destination workspaces.

## Important Limitation: Manual Workspace Creation

Due to limitations in the Bitbucket and Atlassian APIs, **this agent cannot create new workspaces automatically**. You must create the destination workspaces manually in Bitbucket before running the migration.

## Prerequisites

- Python 3.6+
- Git installed on your system

## How to Use

### 1. Install Dependencies

First, install the necessary Python packages using the `requirements.txt` file:

```bash
pip install -r requirements.txt
```

### 2. Create Destination Workspaces

Log in to your destination Bitbucket account and create the workspaces where you want to migrate the repositories. You will need the "Workspace ID" (also known as the "slug") for each destination workspace. The Workspace ID is the unique identifier for your workspace in the URL (e.g., `https://bitbucket.org/your-workspace-id/`).

### 3. Obtain App Passwords

You will need to create an "App password" for both your source and destination Bitbucket accounts. An App password is a special password that grants the script access to your Bitbucket account.

To create an App password:

1.  Log in to your Bitbucket account.
2.  Go to **Personal settings** > **App passwords**.
3.  Click **Create app password**.
4.  Give the App password a descriptive name (e.g., `bitbucket-migration-agent`).
5.  Grant the App password the following permissions:
    *   **Workspaces**: Read
    *   **Repositories**: Read, Write, Admin

6.  Click **Create**.
7.  **Important:** Copy the generated App password and save it somewhere secure. You will not be able to see it again.

Repeat this process for both the source and destination Bitbucket accounts.

### 4. Configure the Migration

Open the `config.json` file and fill in your account details and workspace mapping:

```json
{
  "source_account": {
    "username": "YOUR_SOURCE_BITBUCKET_USERNAME",
    "app_password": "YOUR_SOURCE_BITBUCKET_APP_PASSWORD"
  },
  "destination_account": {
    "username": "YOUR_DESTINATION_BITBUCKET_USERNAME",
    "app_password": "YOUR_DESTINATION_BITBUCKET_APP_PASSWORD"
  },
  "workspace_mapping": [
    {
      "source_workspace_id": "source-workspace-slug-1",
      "destination_workspace_id": "destination-workspace-slug-1"
    },
    {
      "source_workspace_id": "source-workspace-slug-2",
      "destination_workspace_id": "destination-workspace-slug-2"
    }
  ]
}
```

-   Replace the placeholder values for `username` and `app_password` with your Bitbucket usernames and the App passwords you created in the previous step.
-   In the `workspace_mapping` section, replace `source-workspace-slug-1` with the Workspace ID of your source workspace, and `destination-workspace-slug-1` with the Workspace ID of the corresponding destination workspace you created.
-   You can add more workspace mappings to the list if you need to migrate from multiple workspaces.

### 5. Run the Migration

Once you have configured the `config.json` file, you can run the migration script:

```bash
python bitbucket_migrator.py
```

The script will then:
1.  Connect to your source Bitbucket account.
2.  List all repositories in the source workspaces you've defined.
3.  For each repository, it will:
    -   Create a new, private repository with the same name in the corresponding destination workspace.
    -   Clone the source repository to a temporary local directory.
    -   Push all branches and tags to the new destination repository.
    -   Delete the temporary local directory.

The script will print its progress to the console.

## Disclaimer

This script is provided as-is. It is recommended to test the migration on a small number of repositories first to ensure it works as expected. The author is not responsible for any data loss. Always ensure you have backups of your repositories before performing a migration.
