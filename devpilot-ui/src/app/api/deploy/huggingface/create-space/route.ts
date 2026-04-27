/**
 * HuggingFace Create Space API Route
 * Creates a new HuggingFace Space for deployment
 */

import { NextRequest, NextResponse } from 'next/server';

const HF_API = 'https://huggingface.co/api';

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
    const { name, sdk = 'gradio', visibility = 'public' } = body;

    if (!name) {
      return NextResponse.json(
        { error: 'Space name is required' },
        { status: 400 }
      );
    }

    // Get authenticated user info
    const userResponse = await fetch(`${HF_API}/whoami-v2`, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    });

    if (!userResponse.ok) {
      return NextResponse.json(
        { error: 'Invalid HuggingFace token' },
        { status: 401 }
      );
    }

    const userData = await userResponse.json();
    const username = userData.name;

    // Check if space already exists
    const checkResponse = await fetch(`${HF_API}/spaces/${username}/${name}`, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    });

    if (checkResponse.ok) {
      // Space exists, return it
      return NextResponse.json({
        success: true,
        url: `https://huggingface.co/spaces/${username}/${name}`,
        owner: username,
        space: name,
        created: false,
        message: 'Space already exists'
      });
    }

    // Create new space
    const createResponse = await fetch(`${HF_API}/repos/create`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        type: 'space',
        name: name, // Just the space name, not username/name
        sdk,
        private: visibility === 'private',
        hardware: 'cpu-basic' // Free tier hardware
      })
    });

    if (!createResponse.ok) {
      const error = await createResponse.json();
      return NextResponse.json(
        { error: error.error || 'Failed to create space' },
        { status: createResponse.status }
      );
    }

    const spaceData = await createResponse.json();

    return NextResponse.json({
      success: true,
      url: spaceData.url || `https://huggingface.co/spaces/${username}/${name}`,
      owner: username,
      space: name,
      sdk,
      created: true,
      message: 'Space created successfully'
    });

  } catch (error) {
    console.error('HuggingFace create space error:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}
