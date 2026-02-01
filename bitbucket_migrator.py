import json
import os
import requests
import shutil
from git import Repo

BITBUCKET_API_BASE_URL = "https://api.bitbucket.org/2.0"


def load_config():
    """Loads the configuration from config.json."""
    try:
        with open("config.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        print("Error: config.json not found. Please create it.")
        exit(1)
    except json.JSONDecodeError:
        print("Error: config.json is not a valid JSON file.")
        exit(1)


def get_repositories(workspace_id, auth):
    """Gets the list of all repositories for a given workspace."""
    url = f"{BITBUCKET_API_BASE_URL}/repositories/{workspace_id}"
    repositories = []
    while url:
        response = requests.get(url, auth=auth)
        response.raise_for_status()
        data = response.json()
        repositories.extend(data["values"])
        url = data.get("next")
    return repositories


def get_repository(workspace_id, repo_slug, auth):
    """Gets the details of a single repository."""
    url = f"{BITBUCKET_API_BASE_URL}/repositories/{workspace_id}/{repo_slug}"
    response = requests.get(url, auth=auth)
    response.raise_for_status()
    return response.json()


def ensure_project_exists(workspace_id, project_key, project_name, auth):
    """Checks if a project exists, and creates it if it doesn't."""
    url = f"{BITBUCKET_API_BASE_URL}/workspaces/{workspace_id}/projects/{project_key}"
    response = requests.get(url, auth=auth)
    if response.status_code == 200:
        print(f"Project {project_key} already exists in workspace {workspace_id}.")
        return
    elif response.status_code == 404:
        print(f"Project {project_key} does not exist. Creating it...")
        create_url = f"{BITBUCKET_API_BASE_URL}/workspaces/{workspace_id}/projects"
        headers = {"Content-Type": "application/json"}
        data = {
            "key": project_key,
            "name": project_name or project_key,
            "is_private": True
        }
        create_response = requests.post(create_url, auth=auth, headers=headers, json=data)
        if create_response.status_code in (200, 201):
            print(f"Project {project_key} created successfully.")
        else:
            print(f"Failed to create project {project_key}: {create_response.text}")
            create_response.raise_for_status()
    else:
        response.raise_for_status()


def create_repository(workspace_id, repo_slug, auth, project_key=None):
    """Creates a new repository in the destination workspace."""
    url = f"{BITBUCKET_API_BASE_URL}/repositories/{workspace_id}/{repo_slug}"
    headers = {"Content-Type": "application/json"}
    data = {"scm": "git", "is_private": True}
    if project_key:
        data["project"] = {"key": project_key}
    response = requests.post(url, auth=auth, headers=headers, json=data)
    if response.status_code == 200 or response.status_code == 201:
        print(f"Repository {repo_slug} created successfully in workspace {workspace_id}.")
        return response.json()
    elif response.status_code == 400 and "already exists" in response.text:
        print(f"Repository {repo_slug} already exists in workspace {workspace_id}.")
        return get_repository(workspace_id, repo_slug, auth)
    else:
        response.raise_for_status()


def migrate_repository(source_repo, dest_repo_details, source_auth, dest_auth):
    """Clones, re-configures, and pushes a repository."""
    repo_slug = source_repo['slug']
    temp_dir = f"./temp_clone_{repo_slug}"

    source_clone_url = next((link['href'] for link in source_repo['links']['clone'] if link['name'] == 'https'), None)
    dest_clone_url = next((link['href'] for link in dest_repo_details['links']['clone'] if link['name'] == 'https'), None)

    if not source_clone_url or not dest_clone_url:
        print(f"Error: Could not find HTTPS clone URL for {repo_slug}")
        return

    source_clone_url = source_clone_url.replace('https://', f"https://{source_auth[0]}:{source_auth[1]}@")
    dest_clone_url = dest_clone_url.replace('https://', f"https://{dest_auth[0]}:{dest_auth[1]}@")

    print(f"Cloning {repo_slug} from source...")
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)
    Repo.clone_from(source_clone_url, temp_dir)

    cloned_repo = Repo(temp_dir)

    print(f"Pushing {repo_slug} to destination...")
    if 'destination' in cloned_repo.remotes:
        destination_remote = cloned_repo.remotes.destination
        destination_remote.set_url(dest_clone_url)
    else:
        destination_remote = cloned_repo.create_remote('destination', dest_clone_url)

    destination_remote.push(all=True, force=True)
    destination_remote.push(tags=True, force=True)

    print(f"Cleaning up for {repo_slug}...")
    shutil.rmtree(temp_dir)
    print(f"Migration of {repo_slug} completed successfully.")


def main():
    """Main function to orchestrate the migration."""
    config = load_config()
    source_auth = (config["source_account"]["username"], config["source_account"]["app_password"])
    dest_auth = (config["destination_account"]["username"], config["destination_account"]["app_password"])

    for mapping in config["workspace_mapping"]:
        source_workspace = mapping["source_workspace_id"]
        dest_workspace = mapping["destination_workspace_id"]
        dest_project_key = mapping.get("destination_project_key")
        dest_project_name = mapping.get("destination_project_name")

        print(f"\n--- Migrating from workspace '{source_workspace}' to '{dest_workspace}' ---")
        if dest_project_key:
            print(f"Destination project: {dest_project_key} ({dest_project_name or dest_project_key})")

        try:
            repos_to_migrate = []
            if "repositories" in mapping and mapping["repositories"]:
                print(f"Selective migration for {len(mapping['repositories'])} repositories.")
                for repo_slug in mapping["repositories"]:
                    print(f"Fetching details for selective repo: {repo_slug}")
                    try:
                        repo_details = get_repository(source_workspace, repo_slug, source_auth)
                        repos_to_migrate.append(repo_details)
                    except requests.exceptions.HTTPError as e:
                        if e.response.status_code == 404:
                            print(f"Warning: Repository '{repo_slug}' not found in workspace '{source_workspace}'. Skipping.")
                        else:
                            raise
            else:
                print("Full workspace migration. Fetching all repositories.")
                repos_to_migrate = get_repositories(source_workspace, source_auth)

            print(f"Found {len(repos_to_migrate)} repositories to migrate.")

            if dest_project_key:
                ensure_project_exists(dest_workspace, dest_project_key, dest_project_name, dest_auth)

            for repo in repos_to_migrate:
                repo_slug = repo["slug"]
                print(f"\nProcessing repository: {repo_slug}")
                dest_repo_details = create_repository(dest_workspace, repo_slug, dest_auth, dest_project_key)
                migrate_repository(repo, dest_repo_details, source_auth, dest_auth)

        except requests.exceptions.RequestException as e:
            print(f"An API error occurred: {e}")
        except Exception as e:
            print(f"An unexpected error occurred: {e}")

    print("\n--- Migration process finished ---")


if __name__ == "__main__":
    main()
