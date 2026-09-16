import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Upload, AlertTriangle, CheckCircle, Search } from 'lucide-react';
import API from '../api';

type DetectionResult = {
  type: 'fake' | 'suspicious' | 'low_risk';
  score: number;
  verdict: string;
  summary: string;
  modelScope?: string;
};

const Detection = () => {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState<DetectionResult | null>(null);
  const [errorMsg, setErrorMsg] = useState('');

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile) {
      setFile(selectedFile);
      const reader = new FileReader();
      reader.onloadend = () => {
        setPreview(reader.result as string);
      };
      reader.readAsDataURL(selectedFile);
    }
  };

  const handleAnalyze = async () => {
    if (!file) return;

    const token = localStorage.getItem('token');
    setAnalyzing(true);
    setErrorMsg('');

    try {
      const formData = new FormData();
      formData.append('file', file);

      const headers: Record<string, string> = {};
      if (token) {
        headers.Authorization = `Bearer ${token}`;
      }

      const response = await API.post('/detect', formData, { headers });

      const label = response.data.label;
      const fakePercent = Math.round(
        response.data.fake_percentage ?? (response.data.ai_generated_score ?? 0) * 100,
      );
      setResult({
        type: label === 'deepfake' ? 'fake' : label === 'suspicious' ? 'suspicious' : 'low_risk',
        score: label === 'low_risk' ? 100 : fakePercent,
        verdict: response.data.verdict,
        summary: response.data.summary ||
          (label === 'low_risk'
            ? '100% authentic'
            : `${fakePercent}% deepfake likelihood`),
        modelScope: response.data.model_scope,
      });
    } catch (error: any) {
      console.error('Detection error:', error);
      const detail = error?.response?.data?.detail;
      setErrorMsg(detail || 'Detection failed. Please try again.');
      setResult(null);
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="min-h-screen pt-20 px-4">
      <div className="max-w-4xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-gray-800/50 backdrop-blur-sm p-8 rounded-xl shadow-xl"
        >
          <div className="text-center mb-8">
            <h1 className="text-3xl font-bold text-white mb-4">Deepfake Detection</h1>
            <p className="text-gray-400">Upload an image to analyze for potential manipulation</p>
          </div>

          <div className="space-y-8">
            <div className="border-2 border-dashed border-gray-700 rounded-lg p-8">
              <input
                type="file"
                accept="image/*"
                onChange={handleFileChange}
                className="hidden"
                id="file-upload"
              />
              <label
                htmlFor="file-upload"
                className="flex flex-col items-center justify-center cursor-pointer"
              >
                <Upload className="h-12 w-12 text-purple-500 mb-4" />
                <span className="text-sm text-gray-400">
                  {file ? file.name : 'Click to upload or drag and drop'}
                </span>
              </label>
            </div>

            {preview && (
              <div className="space-y-4">
                <div className="aspect-video rounded-lg overflow-hidden bg-gray-900">
                  {file?.type.startsWith('image/') ? (
                    <img
                      src={preview}
                      alt="Preview"
                      className="w-full h-full object-contain"
                    />
                  ) : (
                    <video
                      src={preview}
                      controls
                      className="w-full h-full"
                    />
                  )}
                </div>

                <button
                  onClick={handleAnalyze}
                  disabled={analyzing || !file}
                  className="w-full py-3 px-4 bg-purple-600 text-white rounded-lg hover:bg-purple-700 transition-colors disabled:opacity-50"
                >
                  {analyzing ? 'Analyzing...' : 'Analyze'}
                </button>

                {errorMsg && (
                  <p className="text-sm text-red-400">{errorMsg}</p>
                )}

                {result && (
                  <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className={`p-4 rounded-lg ${
                      result.type === 'fake'
                        ? 'bg-red-900/50 border border-red-700'
                        : result.type === 'suspicious'
                          ? 'bg-yellow-900/50 border border-yellow-700'
                          : 'bg-blue-900/50 border border-blue-700'
                    }`}
                  >
                    <div className="flex items-start space-x-2">
                      {result.type === 'fake' ? (
                        <AlertTriangle className="h-5 w-5 text-red-500" />
                      ) : result.type === 'suspicious' ? (
                        <Search className="h-5 w-5 text-yellow-500" />
                      ) : (
                        <CheckCircle className="h-5 w-5 text-blue-500" />
                      )}
                      <div>
                        <p className="text-white font-medium">
                          {result.summary}
                        </p>
                        <p className="text-gray-300 text-sm mt-1">
                          {result.verdict}
                        </p>
                        {result.modelScope && (
                          <p className="text-sm text-gray-300 mt-1">{result.modelScope}</p>
                        )}
                      </div>
                    </div>
                  </motion.div>
                )}
              </div>
            )}
          </div>
        </motion.div>
      </div>
    </div>
  );
};

export default Detection;
