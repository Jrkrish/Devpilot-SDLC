/**
 * GitHub Create Repo API Route
 * Creates a new GitHub repository and pushes initial code
 */

import { NextRequest, NextResponse } from 'next/server';

const GITHUB_API = 'https://api.github.com';

export async function POST(request: NextRequest) {
  try {
    const authHeader = request.headers.get('authorization');
    if (!authHeader) {
      return NextResponse.json(
        { error: 'Authorization header required' },
        { status: 401 }
      );
    }

    const token = authHeader.replace('Bearer ', '');
    const body = await request.json();
    const { name, description, private: isPrivate = false } = body;

    if (!name) {
      return NextResponse.json(
        { error: 'Repository name is required' },
        { status: 400 }
      );
    }

    // Get authenticated user info
    const userResponse = await fetch(`${GITHUB_API}/user`, {
      headers: {
        'Authorization': `token ${token}`,
        'Accept': 'application/vnd.github.v3+json',
        'User-Agent': 'DevPilot'
      }
    });

    if (!userResponse.ok) {
      return NextResponse.json(
        { error: 'Invalid GitHub token' },
        { status: 401 }
      );
    }

    const userData = await userResponse.json();
    const username = userData.login;

    // Check if repo already exists
    const checkResponse = await fetch(`${GITHUB_API}/repos/${username}/${name}`, {
      headers: {
        'Authorization': `token ${token}`,
        'Accept': 'application/vnd.github.v3+json',
        'User-Agent': 'DevPilot'
      }
    });

    if (checkResponse.ok) {
      // Repo exists, return it
      const existingRepo = await checkResponse.json();
      return NextResponse.json({
        success: true,
        html_url: existingRepo.html_url,
        clone_url: existingRepo.clone_url,
        owner: username,
        repo: name,
        created: false,
        message: 'Repository already exists'
      });
    }

    // Create new repository
    const createResponse = await fetch(`${GITHUB_API}/user/repos`, {
      method: 'POST',
      headers: {
        'Authorization': `token ${token}`,
        'Accept': 'application/vnd.github.v3+json',
        'Content-Type': 'application/json',
        'User-Agent': 'DevPilot'
      },
      body: JSON.stringify({
        name,
        description: description || `DevPilot generated project`,
        private: isPrivate,
        auto_init: true, // Initialize with README
        has_issues: true,
        has_wiki: false,
        has_projects: false
      })
    });

    if (!createResponse.ok) {
      const error = await createResponse.json();
      return NextResponse.json(
        { error: error.message || 'Failed to create repository' },
        { status: createResponse.status }
      );
    }

    const repoData = await createResponse.json();

    return NextResponse.json({
      success: true,
      html_url: repoData.html_url,
      clone_url: repoData.clone_url,
      owner: username,
      repo: name,
      created: true,
      message: 'Repository created successfully'
    });

  } catch (error) {
    console.error('GitHub create repo error:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}
