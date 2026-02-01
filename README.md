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

Open the `config.json` file and fill in your account details and workspace mapping. You can configure the migration to be for a full workspace or for a selection of repositories.

-   Replace the placeholder values for `username` and `app_password` with your Bitbucket usernames and the App passwords you created in the previous step.
-   The `workspace_mapping` section is a list that can contain multiple migration tasks.

#### Full Workspace Migration

To migrate all repositories from one workspace to another, create a mapping object with just the `source_workspace_id` and `destination_workspace_id`.

Example:
```json
{
  "source_workspace_id": "source-workspace-slug-for-full-migration",
  "destination_workspace_id": "destination-workspace-slug-for-full-migration"
}
```

#### Selective Repository Migration

To migrate only specific repositories from a workspace, add a `repositories` list to the mapping object. This list should contain the slugs of the repositories you want to migrate.

Example:
```json
{
  "source_workspace_id": "source-workspace-slug-for-selective-migration",
  "destination_workspace_id": "destination-workspace-slug-for-selective-migration",
  "repositories": [
    "repo-slug-1",
    "repo-slug-2"
  ]
}
```

#### Project-based Segregation

You can also specify a destination project for the migrated repositories. If the project does not exist in the destination workspace, the script will create it.

To do this, add `destination_project_key` (and optionally `destination_project_name`) to the mapping object.

Example:
```json
{
  "source_workspace_id": "source-workspace-slug",
  "destination_workspace_id": "destination-workspace-slug",
  "destination_project_key": "PROJ",
  "destination_project_name": "Project Name"
}
```

This is particularly useful when you want to migrate multiple source workspaces into a single destination workspace while keeping them logically grouped under different projects.

You can combine these options in the `config.json` file.

### 5. Run the Migration

Once you have configured the `config.json` file, you can run the migration script:

```bash
python bitbucket_migrator.py
```

The script will then:
1.  Connect to your source Bitbucket account.
2.  List all repositories in the source workspaces you've defined (or the selected ones).
3.  For each repository, it will:
    -   Create a new, private repository with the same name in the corresponding destination workspace.
    -   Clone the source repository to a temporary local directory.
    -   Push all branches and tags to the new destination repository.
    -   Delete the temporary local directory.

The script will print its progress to the console.

## Disclaimer

This script is provided as-is. It is recommended to test the migration on a small number of repositories first to ensure it works as expected. The author is not responsible for any data loss. Always ensure you have backups of your repositories before performing a migration.
