"""
Example usage of PHP CFG generator.
"""

from .cfg_builder import PHP_CFG

# Example PHP code with various control flow structures
php_code1 = """
<?php
function fibonacci($n) {
    if ($n <= 1) {
        return $n;
    }
    
    $a = 0;
    $b = 1;
    
    for ($i = 2; $i <= $n; $i++) {
        $temp = $a + $b;
        if ($temp % 5 == 0) {
            continue;
        }
        else if ($temp %2 == 0) {
            $temp = $temp * 2;
        }
        else if ($temp > 100) {
            break;
        }
        else {
            $temp = $temp * 3;
        }
        $a = $b;
        $b = $temp;
    }
    
    return $b;
}

function testSwitch($day) {
    switch ($day) {
        case 1:
            echo "Monday";
            break;
        case 2:
            echo "Tuesday";
            break;
        case 3:
            echo "Wednesday";
            break;
        default:
            echo "Other day";
    }
}

function processFile($filePath, $newContent) {
    $fileHandle = null;
    
    try {
        if (!file_exists($filePath)) {
            throw new InvalidArgumentException("File does not exist: $filePath");
        }
        
        $fileHandle = fopen($filePath, 'r+');
        if (!$fileHandle) {
            throw new RuntimeException("Unable to open file: $filePath");
        }
        
        if (fwrite($fileHandle, $newContent) === false) {
            throw new Exception("Failed to write to file");
        }
        
        echo "File processed successfully!\\n";
        return true;
        
    } catch (InvalidArgumentException $e) {
        echo "Parameter error: " . $e->getMessage() . "\\n";
        return false;
        
    } catch (RuntimeException $e) {
        echo "Runtime error: " . $e->getMessage() . "\\n";
        
    } catch (Exception $e) {
        echo "An error occurred: " . $e->getMessage() . "\\n";
        return false;
        
    } finally {
        if ($fileHandle !== null) {
            echo "Closing file handle\\n";
            fclose($fileHandle);
        }
        echo "Function execution completed\\n";
    }
}

function calculateSum($limit) {
    $sum = 0;
    $i = 1;
    
    goto startLoop;
    
    endLoop:
    return $sum;
    
    startLoop:
    do {
        $sum += $i;
        $i++;
        
        if ($i == floor($limit / 2) + 1) {
            goto halfwayMessage;
        }
        
        continueLoop:
    } while ($i <= $limit);
    
    goto endLoop;
    
    halfwayMessage:

    if ($sum > 100) {
        echo "Total sum exceeds 100, terminating script. Current sum: " . $sum . PHP_EOL;
        exit; // Terminate script execution
    }

    goto continueLoop;
}

?>
"""
php_code = """
<?php
function processFile($filePath, $newContent) {
    $fileHandle = null;
    
    try {
        if (!file_exists($filePath)) {
            throw new InvalidArgumentException("File does not exist: $filePath");
        }
        
        $fileHandle = fopen($filePath, 'r+');
        if (!$fileHandle) {
            throw new RuntimeException("Unable to open file: $filePath");
        }
        
        if (fwrite($fileHandle, $newContent) === false) {
            throw new Exception("Failed to write to file");
        }
        
        echo "File processed successfully!\n";
        return true;
        
    } catch (InvalidArgumentException $e) {
        echo "Parameter error: " . $e->getMessage() . "\n";
        return false;
        
    } catch (RuntimeException $e) {
        echo "Runtime error: " . $e->getMessage() . "\n";
        
    } catch (Exception $e) {
        echo "An error occurred: " . $e->getMessage() . "\n";
        return false;
        
    } finally {
        if ($fileHandle !== null) {
            echo "Closing file handle\n";
            fclose($fileHandle);
        }
        echo "Function execution completed\n";
    }
}
?>
"""


def main():
    """Main function to demonstrate PHP CFG generation."""
    # Create PHP CFG instance
    php_cfg = PHP_CFG("php", php_code)

    # Construct CFG for all functions in the code
    php_cfg.construct_cfg()

    # Visualize and save CFG graphs
    php_cfg.see_graph(pdf=False, view=False)

    # Print number of functions analyzed
    print(f"\nAnalyzed {len(php_cfg.cfgs)} functions:")
    for func_name in php_cfg.cfgs.keys():
        print(f"- {func_name}")


if __name__ == "__main__":
    main()
