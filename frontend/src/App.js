import { useState, useEffect, useCallback } from "react";
import "@/App.css";
import axios from "axios";
import { Upload, Image as ImageIcon, CheckCircle, Clock, Stethoscope, Warning } from "@phosphor-icons/react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Toaster, toast } from "sonner";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [isClassifying, setIsClassifying] = useState(false);
  const [currentResult, setCurrentResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [categories, setCategories] = useState([]);
  const [isDragging, setIsDragging] = useState(false);

  useEffect(() => {
    fetchCategories();
    fetchHistory();
  }, []);

  const fetchCategories = async () => {
    try {
      const response = await axios.get(`${API}/categories`);
      setCategories(response.data.categories);
    } catch (error) {
      console.error("Failed to fetch categories:", error);
    }
  };

  const fetchHistory = async () => {
    try {
      const response = await axios.get(`${API}/history`);
      setHistory(response.data);
    } catch (error) {
      console.error("Failed to fetch history:", error);
    }
  };

  const handleFileSelect = (file) => {
    if (file && file.type.startsWith('image/')) {
      setSelectedFile(file);
      const url = URL.createObjectURL(file);
      setPreviewUrl(url);
      setCurrentResult(null);
    } else {
      toast.error("Please select a valid image file");
    }
  };

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files[0];
    handleFileSelect(file);
  }, []);

  const handleDragOver = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.currentTarget === e.target) {
      setIsDragging(false);
    }
  }, []);

  const handleClassify = async () => {
    if (!selectedFile) {
      toast.error("Please select an image first");
      return;
    }

    setIsClassifying(true);
    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
      const response = await axios.post(`${API}/classify`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      
      setCurrentResult(response.data);
      toast.success("Classification completed successfully!");
      fetchHistory();
    } catch (error) {
      console.error("Classification error:", error);
      toast.error("Classification failed. Please try again.");
    } finally {
      setIsClassifying(false);
    }
  };

  const getCategoryColor = (category) => {
    const lowerCategory = category.toLowerCase();
    if (lowerCategory.includes('normal')) {
      return 'bg-secondary text-secondary-foreground';
    } else if (lowerCategory.includes('polyp') || lowerCategory.includes('esophagitis')) {
      return 'bg-destructive/10 text-destructive border border-destructive/20';
    } else {
      return 'bg-accent/10 text-accent border border-accent/20';
    }
  };

  const getConfidenceColor = (confidence) => {
    const lower = confidence.toLowerCase();
    if (lower === 'high') return 'text-green-700';
    if (lower === 'medium') return 'text-yellow-700';
    return 'text-orange-700';
  };

  return (
    <div className="min-h-screen bg-background">
      <Toaster position="top-right" richColors />
      
      <nav className="sticky top-0 z-50 bg-background border-b border-border">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-primary rounded-md flex items-center justify-center">
              <Stethoscope size={24} weight="duotone" className="text-primary-foreground" />
            </div>
            <div>
              <h1 className="text-xl font-extrabold tracking-tight text-foreground">GI Tract Disease Classifier</h1>
              <p className="text-xs text-muted-foreground tracking-wide">AI-Powered Endoscopic Image Analysis</p>
            </div>
          </div>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto px-6 py-12">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          <div className="space-y-8">
            <Card className="p-8 bg-card border border-border rounded-md shadow-sm">
              <h2 className="text-2xl font-semibold mb-6 tracking-tight">Upload Image</h2>
              
              <div
                data-testid="upload-zone"
                className={`upload-zone bg-background border-2 border-dashed border-border rounded-lg p-12 flex flex-col items-center justify-center cursor-pointer ${isDragging ? 'drag-active' : ''}`}
                onDrop={handleDrop}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onClick={() => document.getElementById('file-input').click()}
              >
                <input
                  id="file-input"
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={(e) => handleFileSelect(e.target.files[0])}
                  data-testid="file-input"
                />
                
                {previewUrl ? (
                  <div className="text-center">
                    <img
                      src={previewUrl}
                      alt="Preview"
                      className="max-w-full max-h-64 rounded-md mb-4 border border-border"
                      data-testid="image-preview"
                    />
                    <p className="text-sm text-muted-foreground">{selectedFile?.name}</p>
                  </div>
                ) : (
                  <div className="text-center">
                    <Upload size={48} weight="duotone" className="text-muted-foreground mx-auto mb-4" />
                    <p className="text-base font-medium text-foreground mb-2">Drop your image here or click to browse</p>
                    <p className="text-sm text-muted-foreground">Supports: JPG, PNG, WEBP</p>
                  </div>
                )}
              </div>

              <Button
                data-testid="classify-button"
                onClick={handleClassify}
                disabled={!selectedFile || isClassifying}
                className="w-full mt-6 bg-primary text-primary-foreground rounded-md px-6 py-3 font-medium transition-transform duration-200 hover:-translate-y-[1px] hover:shadow-md disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isClassifying ? (
                  <span className="flex items-center justify-center gap-2">
                    <Clock size={20} weight="duotone" className="animate-spin" />
                    Analyzing...
                  </span>
                ) : (
                  <span className="flex items-center justify-center gap-2">
                    <ImageIcon size={20} weight="duotone" />
                    Classify Image
                  </span>
                )}
              </Button>
            </Card>

            {currentResult && (
              <Card data-testid="classification-result-card" className="classification-card p-8 bg-card border border-border rounded-md shadow-sm">
                <div className="flex items-start gap-3 mb-6">
                  <CheckCircle size={28} weight="duotone" className="text-primary flex-shrink-0 mt-1" />
                  <div>
                    <h3 className="text-xl font-semibold tracking-tight mb-1">Classification Result</h3>
                    <p className="text-sm text-muted-foreground">Analysis completed</p>
                  </div>
                </div>

                <div className="space-y-4">
                  <div>
                    <p className="text-xs uppercase tracking-[0.2em] font-semibold text-muted-foreground mb-2">Predicted Category</p>
                    <span data-testid="disease-category-badge" className={`category-badge inline-block rounded-full px-4 py-2 text-sm font-medium ${getCategoryColor(currentResult.predicted_category)}`}>
                      {currentResult.predicted_category}
                    </span>
                  </div>

                  <div>
                    <p className="text-xs uppercase tracking-[0.2em] font-semibold text-muted-foreground mb-2">Confidence</p>
                    <p data-testid="confidence-level" className={`text-base font-semibold ${getConfidenceColor(currentResult.confidence)}`}>
                      {currentResult.confidence}
                    </p>
                  </div>

                  <div>
                    <p className="text-xs uppercase tracking-[0.2em] font-semibold text-muted-foreground mb-2">Clinical Analysis</p>
                    <p data-testid="analysis-text" className="text-base leading-relaxed text-muted-foreground">
                      {currentResult.analysis}
                    </p>
                  </div>
                </div>
              </Card>
            )}
          </div>

          <div className="space-y-8">
            <Card className="p-8 bg-card border border-border rounded-md shadow-sm">
              <h2 className="text-2xl font-semibold mb-6 tracking-tight">Disease Categories</h2>
              <div className="flex flex-wrap gap-2">
                {categories.map((category, idx) => (
                  <span
                    key={idx}
                    data-testid={`category-${category}`}
                    className={`category-badge rounded-full px-3 py-1 text-xs font-medium ${getCategoryColor(category)}`}
                  >
                    {category}
                  </span>
                ))}
              </div>
            </Card>

            <Card className="p-8 bg-card border border-border rounded-md shadow-sm">
              <h2 className="text-2xl font-semibold mb-6 tracking-tight">Classification History</h2>
              
              {history.length === 0 ? (
                <div className="text-center py-8">
                  <Warning size={40} weight="duotone" className="text-muted-foreground mx-auto mb-3" />
                  <p className="text-sm text-muted-foreground">No classifications yet</p>
                </div>
              ) : (
                <div className="space-y-4 max-h-[600px] overflow-y-auto" data-testid="history-list">
                  {history.map((item) => (
                    <div
                      key={item.id}
                      data-testid={`history-item-${item.id}`}
                      className="p-4 bg-background rounded-md border border-border transition-colors duration-200 hover:bg-secondary/20"
                    >
                      <div className="flex items-start justify-between gap-3 mb-2">
                        <span className={`category-badge rounded-full px-3 py-1 text-xs font-medium ${getCategoryColor(item.predicted_category)}`}>
                          {item.predicted_category}
                        </span>
                        <span className={`text-xs font-semibold ${getConfidenceColor(item.confidence)}`}>
                          {item.confidence}
                        </span>
                      </div>
                      <p className="text-sm text-muted-foreground mb-2">{item.image_name}</p>
                      <p className="text-xs text-muted-foreground">
                        {new Date(item.timestamp).toLocaleString()}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;