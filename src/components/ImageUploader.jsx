import React, { useEffect, useRef, useState } from 'react'
import { Camera, ImagePlus, Loader2, Sparkles, Trash2, Upload, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { toast } from 'sonner'

const MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024
const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/jpg', 'image/png', 'image/webp']
const ALLOWED_IMAGE_EXT_RE = /\.(jpe?g|png|webp)$/i

export function ImageUploader({
  imagePreview,
  onImageSelect,
  onRemoveImage,
  onAnalyze,
  isAnalyzing = false,
  uploadProgress = 0,
}) {
  const fileInputRef = useRef(null)
  const videoRef = useRef(null)
  const streamRef = useRef(null)

  const [isDragging, setIsDragging] = useState(false)
  const [cameraOpen, setCameraOpen] = useState(false)

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop())
      streamRef.current = null
    }
    setCameraOpen(false)
  }

  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop())
      }
    }
  }, [])

  const processFile = (file) => {
    if (!file) return
    const typeOk =
      ALLOWED_IMAGE_TYPES.includes((file.type || '').toLowerCase()) ||
      ALLOWED_IMAGE_EXT_RE.test(file.name || '')
    if (!typeOk) {
      toast.error('Unsupported file format. Please upload a JPG, JPEG, PNG, or WEBP image.')
      return
    }
    if (file.size > MAX_FILE_SIZE_BYTES) {
      toast.error('Image exceeds the 5 MB limit. Please select a smaller file.')
      return
    }
    const reader = new FileReader()
    reader.onload = () => {
      onImageSelect(reader.result, file)
    }
    reader.readAsDataURL(file)
  }

  const handleFileChange = (e) => {
    const file = e.target.files?.[0]
    processFile(file)
    e.target.value = ''
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setIsDragging(false)
    const file = e.dataTransfer.files?.[0]
    processFile(file)
  }

  const handleOpenCamera = async () => {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      toast.error('Camera access is not supported in this browser.')
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment' },
      })
      streamRef.current = stream
      setCameraOpen(true)
      setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream
        }
      }, 60)
    } catch {
      toast.error('Unable to access camera. Please allow permission or upload an image.')
    }
  }

  const handleCapturePhoto = () => {
    const video = videoRef.current
    if (!video) return
    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth || 640
    canvas.height = video.videoHeight || 480
    const ctx = canvas.getContext('2d')
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
    const dataUrl = canvas.toDataURL('image/png')
    canvas.toBlob((blob) => {
      const capturedFile = blob
        ? new File([blob], `camera-capture-${Date.now()}.png`, { type: 'image/png' })
        : null
      stopCamera()
      onImageSelect(dataUrl, capturedFile)
    }, 'image/png')
  }

  return (
    <div className="space-y-4">
      {cameraOpen ? (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-slate-950">
          <div className="relative aspect-video w-full">
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              className="h-full w-full object-cover"
            />
          </div>
          <div className="flex items-center justify-between bg-white p-4">
            <p className="text-xs text-slate-500">Position your meal clearly in the frame.</p>
            <div className="flex items-center gap-2">
              <Button type="button" variant="outline" size="sm" onClick={stopCamera}>
                <X className="h-4 w-4" />
                Cancel
              </Button>
              <Button type="button" size="sm" onClick={handleCapturePhoto}>
                <Camera className="h-4 w-4" />
                Capture Photo
              </Button>
            </div>
          </div>
        </div>
      ) : imagePreview ? (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-slate-50">
          <div className="relative aspect-video max-h-80 w-full overflow-hidden bg-slate-100">
            <img
              src={imagePreview}
              alt="Uploaded meal preview"
              className="h-full w-full object-contain"
            />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 bg-white p-4">
            <Button
              type="button"
              variant="outline"
              onClick={onRemoveImage}
              className="text-red-600 hover:bg-red-50 hover:text-red-700"
            >
              <Trash2 className="h-4 w-4" />
              Remove Image
            </Button>
            <div className="flex items-center gap-2">
              <Button
                type="button"
                variant="outline"
                onClick={() => fileInputRef.current?.click()}
              >
                <Upload className="h-4 w-4" />
                Replace
              </Button>
              <Button type="button" onClick={onAnalyze} disabled={isAnalyzing}>
                {isAnalyzing ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Sparkles className="h-4 w-4" />
                )}
                {isAnalyzing
                  ? uploadProgress > 0 && uploadProgress < 100
                    ? `Uploading (${uploadProgress}%)...`
                    : 'Analyzing Food...'
                  : 'Analyze Food'}
              </Button>
            </div>
          </div>
          {isAnalyzing ? (
            <div className="border-t border-slate-100 bg-slate-50 px-4 py-2.5">
              <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
                <div
                  className="h-full rounded-full bg-emerald-600 transition-all duration-200"
                  style={{ width: `${Math.max(uploadProgress, 12)}%` }}
                />
              </div>
              <p className="mt-1 text-center text-xs text-slate-500">
                {uploadProgress < 100
                  ? `Uploading image (${uploadProgress}%)...`
                  : 'Running MobileNetV2 food classification...'}
              </p>
            </div>
          ) : null}
        </div>
      ) : (
        <div
          onDragOver={(e) => {
            e.preventDefault()
            setIsDragging(true)
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          className={cn(
            'flex flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-12 text-center transition-colors',
            isDragging
              ? 'border-emerald-500 bg-emerald-50/70'
              : 'border-slate-200 bg-slate-50/60 hover:border-emerald-300 hover:bg-slate-50'
          )}
        >
          <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-600">
            <ImagePlus className="h-7 w-7" />
          </div>
          <h3 className="font-display text-base font-semibold text-slate-900">
            Drag & drop your meal photo here
          </h3>
          <p className="mt-1 max-w-sm text-sm text-slate-500">
            Supports JPG, JPEG, PNG, or WEBP images (max 5 MB). Or use your device camera to capture your plate.
          </p>

          <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
            <Button type="button" onClick={() => fileInputRef.current?.click()}>
              <Upload className="h-4 w-4" />
              Upload Image
            </Button>
            <Button type="button" variant="outline" onClick={handleOpenCamera}>
              <Camera className="h-4 w-4" />
              Open Camera
            </Button>
          </div>
        </div>
      )}

      <input
        ref={fileInputRef}
        type="file"
        accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
        onChange={handleFileChange}
        className="hidden"
      />
    </div>
  )
}
