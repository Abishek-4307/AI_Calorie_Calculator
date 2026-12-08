import React, { useState } from 'react'
import { CheckCircle2, Info, ScanLine, Sparkles } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { ImageUploader } from '@/components/ImageUploader'
import { api } from '@/services/api'
import { toast } from 'sonner'

export default function FoodScanner() {
  const [imagePreview, setImagePreview] = useState(null)
  const [selectedFile, setSelectedFile] = useState(null)
  const [uploadedInfo, setUploadedInfo] = useState(null)
  const [analyzeResponse, setAnalyzeResponse] = useState(null)
  const [isProcessing, setIsProcessing] = useState(false)

  const handleImageSelect = async (previewUrl, file) => {
    setImagePreview(previewUrl)
    setSelectedFile(file || null)
    setAnalyzeResponse(null)
    setUploadedInfo(null)

    if (!file) return

    setIsProcessing(true)
    try {
      const uploadRes = await api.uploadScannerImage(file)
      setUploadedInfo(uploadRes)
      toast.success(`Uploaded "${uploadRes.filename}" to backend (${uploadRes.file_size_bytes} bytes).`)
    } catch (err) {
      toast.error(err.message || 'Image upload failed.')
    } finally {
      setIsProcessing(false)
    }
  }

  const handleRemoveImage = () => {
    setImagePreview(null)
    setSelectedFile(null)
    setUploadedInfo(null)
    setAnalyzeResponse(null)
  }

  const handleAnalyze = async () => {
    if (!imagePreview) {
      toast.error('Please upload or capture a meal image first.')
      return
    }

    setIsProcessing(true)
    try {
      let filename = uploadedInfo?.filename
      if (!filename && selectedFile) {
        const uploadRes = await api.uploadScannerImage(selectedFile)
        setUploadedInfo(uploadRes)
        filename = uploadRes.filename
      }

      const res = await api.analyzeScannerImage(filename || null)
      setAnalyzeResponse(res)
      toast.info('Phase 2 endpoint responded: AI recognition is scheduled for Phase 8.')
    } catch (err) {
      toast.error(err.message || 'Unable to reach scanner analysis endpoint.')
    } finally {
      setIsProcessing(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader>
            <div className="flex items-center gap-2">
              <ScanLine className="h-5 w-5 text-emerald-600" />
              <CardTitle>AI Meal Image Scanner</CardTitle>
            </div>
            <CardDescription>
              Upload a JPG, JPEG, or PNG meal photo (stored temporarily on the FastAPI backend) or
              capture one with your camera.
            </CardDescription>
          </CardHeader>

          <CardContent>
            <ImageUploader
              imagePreview={imagePreview}
              onImageSelect={handleImageSelect}
              onRemoveImage={handleRemoveImage}
              onAnalyze={handleAnalyze}
              isAnalyzing={isProcessing}
            />
          </CardContent>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-emerald-600" />
                <CardTitle>Backend Upload & Analysis Status</CardTitle>
              </div>
              <Badge variant="soft">Phase 2 Connected</Badge>
            </div>
            <CardDescription>
              Image upload validation is active; AI food recognition will be integrated in Phase 8.
            </CardDescription>
          </CardHeader>

          <CardContent className="space-y-4">
            {uploadedInfo && (
              <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-4 text-sm">
                <div className="flex items-center gap-2 font-semibold text-emerald-800">
                  <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                  Image Uploaded to FastAPI
                </div>
                <dl className="mt-2.5 space-y-1 text-xs text-slate-700">
                  <div className="flex justify-between">
                    <dt className="text-slate-500">Stored Filename:</dt>
                    <dd className="font-mono font-medium text-slate-900">
                      {uploadedInfo.filename}
                    </dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-slate-500">Content Type:</dt>
                    <dd>{uploadedInfo.content_type}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-slate-500">File Size:</dt>
                    <dd className="tabular-nums">
                      {(uploadedInfo.file_size_bytes / 1024).toFixed(1)} KB
                    </dd>
                  </div>
                </dl>
              </div>
            )}

            {!analyzeResponse ? (
              <div className="flex min-h-56 flex-col items-center justify-center rounded-2xl border border-dashed border-slate-200 bg-slate-50/70 p-6 text-center">
                <ScanLine className="mb-3 h-10 w-10 text-slate-300" />
                <p className="font-medium text-slate-700">Ready to test scanner API</p>
                <p className="mt-1 max-w-xs text-xs text-slate-500">
                  Upload a JPG/PNG image and click &ldquo;Analyze Food&rdquo; to verify the FastAPI
                  upload and Phase 8 placeholder response.
                </p>
              </div>
            ) : (
              <div className="space-y-3 rounded-2xl border border-slate-200 bg-slate-50/70 p-5">
                <div className="flex items-center justify-between">
                  <span className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                    <Info className="h-4 w-4 text-emerald-600" />
                    Analysis Placeholder ({analyzeResponse.phase})
                  </span>
                  <Badge variant="outline">{analyzeResponse.status}</Badge>
                </div>
                <p className="text-sm leading-relaxed text-slate-600">{analyzeResponse.message}</p>
                {analyzeResponse.filename && (
                  <p className="text-xs text-slate-500">
                    Referenced upload:{' '}
                    <span className="font-mono text-slate-700">{analyzeResponse.filename}</span>
                  </p>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
