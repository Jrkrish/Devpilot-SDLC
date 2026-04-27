/**
 * HuggingFace Upload Files API Route
 * Uploads files to an existing HuggingFace Space
 */

import { NextRequest, NextResponse } from 'next/server';

const HF_API = 'https://huggingface.co/api';

interface FileToUpload {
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
    const { owner, space, files } = body;

    if (!owner || !space || !files || files.length === 0) {
      return NextResponse.json(
        { error: 'Owner, space, and files are required' },
        { status: 400 }
      );
    }

    const repoId = `${owner}/${space}`;
    let uploadedCount = 0;

    // Upload each file using the HuggingFace API
    for (const file of files as FileToUpload[]) {
      try {
        // Convert content to base64
        const encodedContent = Buffer.from(file.content).toString('base64');
        
        const uploadResponse = await fetch(
          `${HF_API}/spaces/${repoId}/upload/${file.path}`,
          {
            method: 'POST',
            headers: {
              'Authorization': `Bearer ${token}`,
              'Content-Type': 'application/json'
            },
            body: JSON.stringify({
              content: encodedContent,
              encoding: 'base64'
            })
          }
        );

        if (uploadResponse.ok) {
          uploadedCount++;
        } else {
          // Try alternative upload method using commit API
          const commitResponse = await fetch(
            `https://huggingface.co/api/spaces/${repoId}/commit/main`,
            {
              method: 'POST',
              headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
              },
              body: JSON.stringify({
                summary: `Add ${file.path} via DevPilot`,
                files: [{
                  path: file.path,
                  content: file.content
                }]
              })
            }
          );
          
          if (commitResponse.ok) {
            uploadedCount++;
          }
        }
      } catch (err) {
        console.error(`Failed to upload ${file.path}:`, err);
        // Continue with other files
      }
    }

    return NextResponse.json({
      success: true,
      filesUploaded: uploadedCount,
      totalFiles: files.length,
      space: `${owner}/${space}`,
      message: uploadedCount > 0 
        ? `Successfully uploaded ${uploadedCount}/${files.length} files to ${repoId}`
        : 'No files uploaded - manual upload may be required'
    });

  } catch (error) {
    console.error('HuggingFace upload files error:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}
