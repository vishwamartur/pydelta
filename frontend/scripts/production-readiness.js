#!/usr/bin/env node

/**
 * HFT Trading System Production Readiness Checker
 * Comprehensive validation for production deployment
 */

const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

class ProductionReadinessChecker {
  constructor() {
    this.checks = [];
    this.warnings = [];
    this.errors = [];
  }

  /**
   * Run all production readiness checks
   */
  async runAllChecks() {
    console.log('🚀 HFT Trading System - Production Readiness Check\n');

    try {
      await this.checkEnvironmentVariables();
      await this.checkDependencies();
      await this.checkBuildConfiguration();
      await this.checkSecurityConfiguration();
      await this.checkPerformanceOptimizations();
      await this.checkDocumentation();
      await this.checkTestCoverage();
      await this.checkTypeScriptConfiguration();
      await this.checkLinting();
      await this.checkBundleSize();
      
      this.printSummary();
      
      if (this.errors.length > 0) {
        process.exit(1);
      }
    } catch (error) {
      console.error('❌ Production readiness check failed:', error.message);
      process.exit(1);
    }
  }

  /**
   * Check environment variables
   */
  async checkEnvironmentVariables() {
    console.log('📋 Checking environment variables...');
    
    const requiredEnvVars = [
      'NEXT_PUBLIC_API_URL',
      'NEXT_PUBLIC_WS_URL',
      'NODE_ENV'
    ];

    const optionalEnvVars = [
      'NEXT_PUBLIC_SENTRY_DSN',
      'NEXT_PUBLIC_ANALYTICS_ID',
      'NEXT_PUBLIC_APP_VERSION'
    ];

    requiredEnvVars.forEach(envVar => {
      if (!process.env[envVar]) {
        this.errors.push(`Missing required environment variable: ${envVar}`);
      } else {
        this.checks.push(`✅ ${envVar} is set`);
      }
    });

    optionalEnvVars.forEach(envVar => {
      if (!process.env[envVar]) {
        this.warnings.push(`Optional environment variable not set: ${envVar}`);
      } else {
        this.checks.push(`✅ ${envVar} is set`);
      }
    });

    // Check NODE_ENV is production
    if (process.env.NODE_ENV !== 'production') {
      this.warnings.push('NODE_ENV is not set to "production"');
    }
  }

  /**
   * Check dependencies
   */
  async checkDependencies() {
    console.log('📦 Checking dependencies...');
    
    try {
      const packageJson = JSON.parse(fs.readFileSync('package.json', 'utf8'));
      
      // Check for security vulnerabilities
      try {
        execSync('npm audit --audit-level=high', { stdio: 'pipe' });
        this.checks.push('✅ No high-severity security vulnerabilities found');
      } catch (error) {
        this.errors.push('High-severity security vulnerabilities found. Run "npm audit fix"');
      }

      // Check for outdated dependencies
      try {
        const outdated = execSync('npm outdated --json', { stdio: 'pipe' }).toString();
        const outdatedPackages = JSON.parse(outdated || '{}');
        
        if (Object.keys(outdatedPackages).length > 0) {
          this.warnings.push(`${Object.keys(outdatedPackages).length} outdated dependencies found`);
        } else {
          this.checks.push('✅ All dependencies are up to date');
        }
      } catch (error) {
        // npm outdated returns exit code 1 when outdated packages exist
        this.warnings.push('Some dependencies may be outdated');
      }

      // Check for production dependencies
      const prodDeps = Object.keys(packageJson.dependencies || {});
      if (prodDeps.length === 0) {
        this.warnings.push('No production dependencies found');
      } else {
        this.checks.push(`✅ ${prodDeps.length} production dependencies`);
      }

    } catch (error) {
      this.errors.push('Failed to check dependencies: ' + error.message);
    }
  }

  /**
   * Check build configuration
   */
  async checkBuildConfiguration() {
    console.log('🔧 Checking build configuration...');
    
    // Check Next.js configuration
    if (fs.existsSync('next.config.js')) {
      this.checks.push('✅ next.config.js exists');
      
      try {
        const nextConfig = require(path.resolve('next.config.js'));
        
        // Check for production optimizations
        if (nextConfig.compress !== false) {
          this.checks.push('✅ Compression enabled');
        }
        
        if (nextConfig.poweredByHeader === false) {
          this.checks.push('✅ X-Powered-By header disabled');
        } else {
          this.warnings.push('Consider disabling X-Powered-By header for security');
        }
        
      } catch (error) {
        this.warnings.push('Could not validate next.config.js');
      }
    } else {
      this.warnings.push('next.config.js not found');
    }

    // Check TypeScript configuration
    if (fs.existsSync('tsconfig.json')) {
      this.checks.push('✅ tsconfig.json exists');
      
      try {
        const tsConfig = JSON.parse(fs.readFileSync('tsconfig.json', 'utf8'));
        
        if (tsConfig.compilerOptions?.strict) {
          this.checks.push('✅ TypeScript strict mode enabled');
        } else {
          this.warnings.push('Consider enabling TypeScript strict mode');
        }
        
      } catch (error) {
        this.warnings.push('Could not validate tsconfig.json');
      }
    } else {
      this.errors.push('tsconfig.json not found');
    }
  }

  /**
   * Check security configuration
   */
  async checkSecurityConfiguration() {
    console.log('🔒 Checking security configuration...');
    
    // Check for security headers
    const securityFiles = [
      'middleware.ts',
      'middleware.js',
      '_middleware.ts',
      '_middleware.js'
    ];
    
    const hasMiddleware = securityFiles.some(file => fs.existsSync(`src/${file}`) || fs.existsSync(file));
    
    if (hasMiddleware) {
      this.checks.push('✅ Middleware file found');
    } else {
      this.warnings.push('Consider adding middleware for security headers');
    }

    // Check for environment variable validation
    const configFiles = [
      'src/lib/config/hft-config.ts',
      'src/config/index.ts',
      'config/index.ts'
    ];
    
    const hasConfig = configFiles.some(file => fs.existsSync(file));
    
    if (hasConfig) {
      this.checks.push('✅ Configuration validation found');
    } else {
      this.warnings.push('Consider adding environment variable validation');
    }
  }

  /**
   * Check performance optimizations
   */
  async checkPerformanceOptimizations() {
    console.log('⚡ Checking performance optimizations...');
    
    // Check for bundle analyzer
    const packageJson = JSON.parse(fs.readFileSync('package.json', 'utf8'));
    
    if (packageJson.devDependencies?.['@next/bundle-analyzer']) {
      this.checks.push('✅ Bundle analyzer available');
    } else {
      this.warnings.push('Consider adding @next/bundle-analyzer for bundle optimization');
    }

    // Check for image optimization
    if (fs.existsSync('public')) {
      const publicFiles = fs.readdirSync('public', { recursive: true });
      const imageFiles = publicFiles.filter(file => 
        typeof file === 'string' && /\.(jpg|jpeg|png|gif|webp|svg)$/i.test(file)
      );
      
      if (imageFiles.length > 0) {
        this.checks.push(`✅ ${imageFiles.length} images found in public directory`);
        this.warnings.push('Ensure images are optimized for production');
      }
    }

    // Check for service worker
    if (fs.existsSync('public/sw.js') || fs.existsSync('src/sw.js')) {
      this.checks.push('✅ Service worker found');
    } else {
      this.warnings.push('Consider adding a service worker for offline functionality');
    }
  }

  /**
   * Check documentation
   */
  async checkDocumentation() {
    console.log('📚 Checking documentation...');
    
    const docFiles = [
      'README.md',
      'DEPLOYMENT.md',
      'API.md',
      'CONTRIBUTING.md'
    ];
    
    docFiles.forEach(file => {
      if (fs.existsSync(file)) {
        this.checks.push(`✅ ${file} exists`);
      } else {
        this.warnings.push(`Consider adding ${file}`);
      }
    });

    // Check for inline documentation
    const srcFiles = this.getSourceFiles('src');
    const documentedFiles = srcFiles.filter(file => {
      const content = fs.readFileSync(file, 'utf8');
      return content.includes('/**') || content.includes('//');
    });

    const documentationRatio = documentedFiles.length / srcFiles.length;
    
    if (documentationRatio > 0.8) {
      this.checks.push('✅ Good inline documentation coverage');
    } else if (documentationRatio > 0.5) {
      this.warnings.push('Consider improving inline documentation');
    } else {
      this.warnings.push('Low inline documentation coverage');
    }
  }

  /**
   * Check test coverage
   */
  async checkTestCoverage() {
    console.log('🧪 Checking test coverage...');
    
    const testFiles = this.getSourceFiles('src', /\.(test|spec)\.(ts|tsx|js|jsx)$/);
    const sourceFiles = this.getSourceFiles('src', /\.(ts|tsx|js|jsx)$/, /\.(test|spec)\./);
    
    if (testFiles.length === 0) {
      this.warnings.push('No test files found');
      return;
    }

    const testCoverage = testFiles.length / sourceFiles.length;
    
    if (testCoverage > 0.7) {
      this.checks.push(`✅ Good test coverage: ${testFiles.length} test files`);
    } else if (testCoverage > 0.3) {
      this.warnings.push(`Moderate test coverage: ${testFiles.length} test files`);
    } else {
      this.warnings.push(`Low test coverage: ${testFiles.length} test files`);
    }

    // Check for integration tests
    const integrationTests = testFiles.filter(file => 
      file.includes('integration') || file.includes('e2e')
    );
    
    if (integrationTests.length > 0) {
      this.checks.push(`✅ ${integrationTests.length} integration test files found`);
    } else {
      this.warnings.push('Consider adding integration tests');
    }
  }

  /**
   * Check TypeScript configuration
   */
  async checkTypeScriptConfiguration() {
    console.log('📝 Checking TypeScript configuration...');
    
    try {
      execSync('npx tsc --noEmit', { stdio: 'pipe' });
      this.checks.push('✅ TypeScript compilation successful');
    } catch (error) {
      this.errors.push('TypeScript compilation errors found');
    }
  }

  /**
   * Check linting
   */
  async checkLinting() {
    console.log('🔍 Checking linting...');
    
    try {
      execSync('npm run lint', { stdio: 'pipe' });
      this.checks.push('✅ Linting passed');
    } catch (error) {
      this.warnings.push('Linting issues found');
    }
  }

  /**
   * Check bundle size
   */
  async checkBundleSize() {
    console.log('📊 Checking bundle size...');
    
    try {
      execSync('npm run build', { stdio: 'pipe' });
      this.checks.push('✅ Build successful');
      
      // Check for .next directory
      if (fs.existsSync('.next')) {
        this.checks.push('✅ Build artifacts generated');
      }
      
    } catch (error) {
      this.errors.push('Build failed: ' + error.message);
    }
  }

  /**
   * Get source files recursively
   */
  getSourceFiles(dir, include = /\.(ts|tsx|js|jsx)$/, exclude = null) {
    const files = [];
    
    const walk = (currentDir) => {
      const items = fs.readdirSync(currentDir);
      
      items.forEach(item => {
        const fullPath = path.join(currentDir, item);
        const stat = fs.statSync(fullPath);
        
        if (stat.isDirectory() && !item.startsWith('.') && item !== 'node_modules') {
          walk(fullPath);
        } else if (stat.isFile() && include.test(item)) {
          if (!exclude || !exclude.test(item)) {
            files.push(fullPath);
          }
        }
      });
    };
    
    if (fs.existsSync(dir)) {
      walk(dir);
    }
    
    return files;
  }

  /**
   * Print summary
   */
  printSummary() {
    console.log('\n📋 Production Readiness Summary\n');
    
    console.log('✅ Checks Passed:');
    this.checks.forEach(check => console.log(`  ${check}`));
    
    if (this.warnings.length > 0) {
      console.log('\n⚠️  Warnings:');
      this.warnings.forEach(warning => console.log(`  ⚠️  ${warning}`));
    }
    
    if (this.errors.length > 0) {
      console.log('\n❌ Errors:');
      this.errors.forEach(error => console.log(`  ❌ ${error}`));
    }
    
    console.log(`\n📊 Summary: ${this.checks.length} passed, ${this.warnings.length} warnings, ${this.errors.length} errors\n`);
    
    if (this.errors.length === 0) {
      console.log('🎉 System is ready for production deployment!');
    } else {
      console.log('❌ Please fix the errors before deploying to production.');
    }
  }
}

// Run the checker
if (require.main === module) {
  const checker = new ProductionReadinessChecker();
  checker.runAllChecks().catch(console.error);
}

module.exports = ProductionReadinessChecker;
