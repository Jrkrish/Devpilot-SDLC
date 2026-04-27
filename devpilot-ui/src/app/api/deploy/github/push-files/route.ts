/**
 * GitHub Push Files API Route
 * Pushes generated code files to an existing GitHub repository
 */

import { NextRequest, NextResponse } from 'next/server';

const GITHUB_API = 'https://api.github.com';

interface FileToCommit {
  path: string;
  content: string;
}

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
    const { owner, repo, files, commitMessage = 'Initial commit from DevPilot' } = body;

    if (!owner || !repo || !files || files.length === 0) {
      return NextResponse.json(
        { error: 'Owner, repo, and files are required' },
        { status: 400 }
      );
    }

    // Get the default branch reference
    const refResponse = await fetch(`${GITHUB_API}/repos/${owner}/${repo}/git/ref/heads/main`, {
      headers: {
        'Authorization': `token ${token}`,
        'Accept': 'application/vnd.github.v3+json',
        'User-Agent': 'DevPilot'
      }
    });

    if (!refResponse.ok) {
      // Try 'master' if 'main' doesn't exist
      const masterResponse = await fetch(`${GITHUB_API}/repos/${owner}/${repo}/git/ref/heads/master`, {
        headers: {
          'Authorization': `token ${token}`,
          'Accept': 'application/vnd.github.v3+json',
          'User-Agent': 'DevPilot'
        }
      });
      
      if (!masterResponse.ok) {
        return NextResponse.json(
          { error: 'Could not find default branch' },
          { status: 404 }
        );
      }
    }

    const refData = await (refResponse.ok ? refResponse.json() : 
      (await fetch(`${GITHUB_API}/repos/${owner}/${repo}/git/ref/heads/master`, {
        headers: {
          'Authorization': `token ${token}`,
          'Accept': 'application/vnd.github.v3+json',
          'User-Agent': 'DevPilot'
        }
      })).json());
    
    const baseSha = refData.object.sha;
    const branch = refResponse.ok ? 'main' : 'master';

    // Get the base tree
    const baseTreeResponse = await fetch(`${GITHUB_API}/repos/${owner}/${repo}/git/trees/${baseSha}`, {
      headers: {
        'Authorization': `token ${token}`,
        'Accept': 'application/vnd.github.v3+json',
        'User-Agent': 'DevPilot'
      }
    });

    if (!baseTreeResponse.ok) {
      return NextResponse.json(
        { error: 'Could not get base tree' },
        { status: 500 }
      );
    }

    // Create blobs for each file
    const treeItems = [];
    for (const file of files as FileToCommit[]) {
      const blobResponse = await fetch(`${GITHUB_API}/repos/${owner}/${repo}/git/blobs`, {
        method: 'POST',
        headers: {
          'Authorization': `token ${token}`,
          'Accept': 'application/vnd.github.v3+json',
          'Content-Type': 'application/json',
          'User-Agent': 'DevPilot'
        },
        body: JSON.stringify({
          content: Buffer.from(file.content).toString('base64'),
          encoding: 'base64'
        })
      });

      if (!blobResponse.ok) {
        console.error(`Failed to create blob for ${file.path}`);
        continue;
      }

      const blobData = await blobResponse.json();
      treeItems.push({
        path: file.path,
        mode: '100644',
        type: 'blob',
        sha: blobData.sha
      });
    }

    // Create new tree
    const treeResponse = await fetch(`${GITHUB_API}/repos/${owner}/${repo}/git/trees`, {
      method: 'POST',
      headers: {
        'Authorization': `token ${token}`,
        'Accept': 'application/vnd.github.v3+json',
        'Content-Type': 'application/json',
        'User-Agent': 'DevPilot'
      },
      body: JSON.stringify({
        base_tree: baseSha,
        tree: treeItems
      })
    });

    if (!treeResponse.ok) {
      return NextResponse.json(
        { error: 'Failed to create tree' },
        { status: 500 }
      );
    }

    const treeData = await treeResponse.json();

    // Create commit
    const commitResponse = await fetch(`${GITHUB_API}/repos/${owner}/${repo}/git/commits`, {
      method: 'POST',
      headers: {
        'Authorization': `token ${token}`,
        'Accept': 'application/vnd.github.v3+json',
        'Content-Type': 'application/json',
        'User-Agent': 'DevPilot'
      },
      body: JSON.stringify({
        message: commitMessage,
        tree: treeData.sha,
        parents: [baseSha]
      })
    });

    if (!commitResponse.ok) {
      return NextResponse.json(
        { error: 'Failed to create commit' },
        { status: 500 }
      );
    }

    const commitData = await commitResponse.json();

    // Update reference
    const updateRefResponse = await fetch(`${GITHUB_API}/repos/${owner}/${repo}/git/refs/heads/${branch}`, {
      method: 'PATCH',
      headers: {
        'Authorization': `token ${token}`,
        'Accept': 'application/vnd.github.v3+json',
        'Content-Type': 'application/json',
        'User-Agent': 'DevPilot'
      },
      body: JSON.stringify({
        sha: commitData.sha,
        force: false
      })
    });

    if (!updateRefResponse.ok) {
      return NextResponse.json(
        { error: 'Failed to update branch reference' },
        { status: 500 }
      );
    }

    return NextResponse.json({
      success: true,
      commitSha: commitData.sha,
      filesCommitted: treeItems.length,
      branch,
      message: `Successfully pushed ${treeItems.length} files to ${owner}/${repo}`
    });

  } catch (error) {
    console.error('GitHub push files error:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}
