// swift modele/beit_hamikdash_detourer.swift <photo> <masque.png> — le personnage en blanc, le fond en noir (Vision, macOS 14).
import AppKit
import CoreImage
import Vision

let (photo, sortie) = (CommandLine.arguments[1], CommandLine.arguments[2])
let lecture = VNImageRequestHandler(url: URL(fileURLWithPath: photo))
let demande = VNGenerateForegroundInstanceMaskRequest()
try lecture.perform([demande])
guard let vu = demande.results?.first else { fatalError("personne sur \(photo)") }
let masque = CIImage(cvPixelBuffer: try vu.generateScaledMaskForImage(forInstances: vu.allInstances, from: lecture))
try CIContext().writePNGRepresentation(of: masque, to: URL(fileURLWithPath: sortie), format: .L8, colorSpace: CGColorSpaceCreateDeviceGray())
