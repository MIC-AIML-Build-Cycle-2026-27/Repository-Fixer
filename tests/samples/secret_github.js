const { Octokit } = require("@octokit/rest");

const GITHUB_TOKEN = "ghp_aB3dE6gH9jK2mN5pQ8sT1vW4yZ7bC0eF3hJ6";

module.exports = new Octokit({ auth: GITHUB_TOKEN });
